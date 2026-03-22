---
title: PDF Worker
emoji: 📄
colorFrom: green
colorTo: blue
sdk: docker
pinned: false
license: mit
---

# PDF Worker Space

PDF extraction, conversion, and merging service.

## Endpoints

### POST /extract
Extract text and tables from a PDF.

```json
{
  "url": "https://example.com/document.pdf",
  "pages": "all"  // or [1, 2, 3]
}
```

Response:
```json
{
  "text": "...",
  "tables": [[["col1", "col2"], ["val1", "val2"]]],
  "metadata": {"pages": 10, "metadata": {...}}
}
```

### POST /convert
Convert PDF to another format.

```json
{
  "url": "https://example.com/document.pdf",
  "target_format": "txt"  // or "md", "html"
}
```

Response:
```json
{
  "content": "..."
}
```

### POST /merge
Merge multiple PDFs into one.

```json
{
  "urls": ["https://example.com/doc1.pdf", "https://example.com/doc2.pdf"]
}
```

Response:
```json
{
  "merged_pdf_base64": "JVBERi0xLjQK..."
}
```

### GET /health
Health check (requires auth).

## Authentication

All endpoints require `X-Worker-Token` header with the shared `WORKER_SECRET`.

## Libraries

- pdfplumber - PDF text/table extraction
- pandoc - Document conversion
- poppler-utils - PDF utilities (pdftotext)
- pypdf - PDF merging fallback

## Build Time

~2-3 minutes

## RAM Usage

~500MB typical
