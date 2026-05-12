# RAG Data Ingestion Samples

This contains almost all possible documents to test for data ingestion phase.

A compact collection of sample documents for testing Retrieval-Augmented Generation (RAG) ingestion pipelines. Use these examples to validate parsing, OCR, encoding handling, deduplication, and chunking across common document types and edge cases.

_**Note:** This is mostly AI so can/might have irrelevant or wrong information. Just Use for testing `Data Ingestion Phase`._

```
artifacts/data_ingestion_docs/
├── pdf/
│   ├── clean_simple.pdf          — baseline, should parse perfectly
│   ├── academic_multicol.pdf     — two-column layout; pdfminer/pypdf will 
│   │                               interleave columns → garbled chunks
│   ├── financial_tables.pdf      — tables; test if table rows survive chunking
│   ├── scanned_clean.pdf         — image-only, zero text layer; parser 
│   │                               returns empty string silently
│   ├── scanned_noisy.pdf         — same + pixel noise; OCR accuracy degrades
│   ├── large_100pages.pdf        — 100+ pages; test memory and batch handling
│   ├── watermarked.pdf           — "CONFIDENTIAL" diagonal watermark over text
│   ├── password_protected.pdf    — password: test123; should raise, not hang
│   └── corrupted.pdf             — truncated at 40%; xref table destroyed
│
├── html/
│   ├── wikipedia_article.html    — clean structure, easy parse
│   ├── news_with_sidebar.html    — nav + sidebar + ads pollute content
│   └── js_rendered.html          — all content in JS; static parser returns 
│                                   "Loading..." only
├── office/
│   ├── report_with_tracked_changes.docx  — simulated red/blue edit markup
│   ├── slides.pptx               — test speaker notes extraction vs slide body
│   └── spreadsheet.xlsx          — 2 sheets; tabular data ≠ prose chunks
│
├── code/
│   ├── module.py                 — Python with docstrings + type hints
│   └── notebook.ipynb            — JSON with mixed code + markdown + outputs
│
├── edge_cases/
│   ├── empty.txt                 — 0 bytes; should not crash pipeline
│   ├── single_word.txt           — 1 token; chunk size edge case
│   ├── latin1_encoding.txt       — Latin-1 encoded; UTF-8 decoder will throw
│   ├── arabic_rtl.txt            — RTL text; test tokenizer direction handling
│   ├── mixed_encoding_nightmare.txt — UTF-8 with Latin chars + symbols
│   ├── near_duplicate.txt        — same content as clean_simple.pdf; 
│   │                               semantic dedup should catch this
│   └── duplicate_of_clean_simple.pdf — exact binary copy; hash dedup test
│
├── email/
│   ├── sample.eml                — single email with headers + body
│   └── thread.eml                — quoted reply thread; test thread unwinding
│
├── images/
│   ├── clean_printed_text.png        — crisp scan of typed text; OCR baseline
│   ├── handwritten_note.jpg          — cursive/messy handwriting; OCR degrades badly
│   ├── low_resolution.jpg            — <100 DPI; Tesseract/EasyOCR fails silently
│   ├── rotated_skewed.png            — 15° tilt; test deskewing pre-processing
│   ├── dark_low_contrast.jpg         — dark bg, dark text; binarization challenge
│   ├── chart_bar.png                 — bar chart; pure visual, no embedded text
│   ├── chart_with_labels.png         — chart + axis labels + legend text
│   ├── screenshot_ui.png             — browser/app screenshot; mixed UI + content
│   ├── infographic.png               — dense layout, mixed text + icons + colors
│   ├── diagram_flowchart.png         — boxes + arrows; test if structure is captured
│   ├── table_as_image.png            — a table rendered as image, not HTML/PDF table
│   ├── multilingual_mixed.png        — English + Hindi/Arabic in same image
│   ├── no_text_at_all.jpg            — landscape photo; OCR returns empty string
│   ├── compressed_artifact.jpg       — heavy JPEG compression; pixel artifacts
│   └── embedded_in_doc_extracted.png — an image extracted from a docx/pdf; 
│                                       tests your extraction + re-OCR pipeline
│
└── data/
    ├── sample.csv                — chunk metadata table
    ├── sample.json               — nested pipeline config
    ├── sample.jsonl              — one record per line; Q&A eval dataset
    └── sample.tsv                — tab-separated; test delimiter detection
```

Three things to pay close attention to when you run ingestion on these:
1. Silent failures are worse than crashes. scanned_clean.pdf and js_rendered.html will return empty strings with no exception. Your pipeline needs to detect zero-content output and flag it, not silently create empty chunks.
2. academic_multicol.pdf is your real test. Run pdfminer or pypdf on it, print the raw extracted text, and look at whether column 1 and column 2 are interleaved. They will be. This is the case that kills recall silently.
3. latin1_encoding.txt will throw a UnicodeDecodeError if you open it with open(f, encoding='utf-8'). The correct fix is errors='replace' or charset detection with chardet. Make that decision explicitly — don't just swallow the error.

---
Special thanks to Claude AI, it helped me a lot while creating this sample dataset.

**Note: If you think anything is missing just add it and ask for PR, But please make sure file size it as less as possible.**