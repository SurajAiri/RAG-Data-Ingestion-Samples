"""
retrieval.py — Hybrid retrieval pipeline for RAG systems.

This module implements the full retrieval stack:
  - Dense vector search (bi-encoder)
  - Sparse keyword search (BM25)
  - Reciprocal Rank Fusion (RRF) for result merging
  - Cross-encoder reranking

Design principle: tools over LLMs. Every step is deterministic
and measurable. The LLM only handles final generation.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import time
import logging

logger = logging.getLogger(__name__)


@dataclass
class RetrievalResult:
    """A single retrieved document chunk with its scores."""
    chunk_id: str
    content: str
    source: str
    dense_score: float = 0.0
    bm25_score: float = 0.0
    rrf_score: float = 0.0
    rerank_score: Optional[float] = None
    metadata: dict = field(default_factory=dict)

    @property
    def final_score(self) -> float:
        """Return rerank score if available, else RRF score."""
        return self.rerank_score if self.rerank_score is not None else self.rrf_score


class HybridRetriever:
    """
    Combines dense vector search and BM25 keyword search via RRF.

    Parameters
    ----------
    vector_store : VectorStore
        Qdrant or pgvector client for dense retrieval.
    bm25_index : BM25Index
        rank_bm25 BM25Okapi wrapper for keyword search.
    reranker : Reranker, optional
        Cohere or BGE cross-encoder for reranking.
    k : int
        Number of results to retrieve per strategy before fusion.
    rrf_k : int
        RRF constant (60 is the standard default).
    """

    def __init__(self, vector_store, bm25_index, reranker=None, k=20, rrf_k=60):
        self.vector_store = vector_store
        self.bm25_index = bm25_index
        self.reranker = reranker
        self.k = k
        self.rrf_k = rrf_k
        self._call_count = 0
        self._total_latency_ms = 0.0

    def retrieve(self, query: str, top_n: int = 5,
                 metadata_filter: Optional[dict] = None) -> list[RetrievalResult]:
        """
        Run hybrid retrieval for a query.

        Parameters
        ----------
        query : str
            User query string.
        top_n : int
            Final number of results to return after reranking.
        metadata_filter : dict, optional
            Key-value pairs for metadata filtering (e.g., {"source": "annual_report"}).

        Returns
        -------
        list[RetrievalResult]
            Ranked results, most relevant first.
        """
        t0 = time.monotonic()

        # Step 1: Dense retrieval
        dense_results = self._dense_search(query, metadata_filter)

        # Step 2: BM25 retrieval
        bm25_results = self._bm25_search(query)

        # Step 3: Fuse rankings with RRF
        fused = self._reciprocal_rank_fusion(dense_results, bm25_results)

        # Step 4: Optional reranking
        if self.reranker is not None:
            final = self._rerank(query, fused[:self.k], top_n)
        else:
            final = fused[:top_n]

        latency_ms = (time.monotonic() - t0) * 1000
        self._update_metrics(latency_ms)
        logger.debug(
            "retrieve() query=%r top_n=%d latency_ms=%.1f results=%d",
            query[:50], top_n, latency_ms, len(final)
        )

        return final

    def _dense_search(self, query: str, metadata_filter=None) -> list[RetrievalResult]:
        """Embed query and search vector store."""
        raise NotImplementedError("Subclass must implement _dense_search")

    def _bm25_search(self, query: str) -> list[RetrievalResult]:
        """Tokenise query and search BM25 index."""
        raise NotImplementedError("Subclass must implement _bm25_search")

    def _reciprocal_rank_fusion(
        self,
        dense: list[RetrievalResult],
        bm25: list[RetrievalResult],
    ) -> list[RetrievalResult]:
        """
        Merge two ranked lists using Reciprocal Rank Fusion.

        RRF score = sum of 1 / (k + rank_i) across all lists where
        the document appears. Documents appearing in both lists
        get higher scores than those appearing in only one.
        """
        scores: dict[str, float] = {}
        results_map: dict[str, RetrievalResult] = {}

        for rank, result in enumerate(dense, 1):
            scores[result.chunk_id] = scores.get(result.chunk_id, 0) + 1 / (self.rrf_k + rank)
            result.rrf_score = scores[result.chunk_id]
            results_map[result.chunk_id] = result

        for rank, result in enumerate(bm25, 1):
            scores[result.chunk_id] = scores.get(result.chunk_id, 0) + 1 / (self.rrf_k + rank)
            result.rrf_score = scores[result.chunk_id]
            results_map[result.chunk_id] = result

        merged = sorted(results_map.values(), key=lambda r: scores[r.chunk_id], reverse=True)
        for r in merged:
            r.rrf_score = scores[r.chunk_id]
        return merged

    def _rerank(self, query: str, candidates: list[RetrievalResult],
                top_n: int) -> list[RetrievalResult]:
        """Pass candidates through cross-encoder reranker."""
        raise NotImplementedError("Subclass must implement _rerank")

    def _update_metrics(self, latency_ms: float):
        self._call_count += 1
        self._total_latency_ms += latency_ms

    @property
    def avg_latency_ms(self) -> float:
        if self._call_count == 0:
            return 0.0
        return self._total_latency_ms / self._call_count

    def stats(self) -> dict:
        return {
            "call_count": self._call_count,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "total_latency_ms": round(self._total_latency_ms, 2),
        }
