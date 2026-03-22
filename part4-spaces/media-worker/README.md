---
title: Media Worker
emoji: 🎬
colorFrom: indigo
colorTo: purple
sdk: docker
pinned: false
license: mit
---

# Media Worker Space

Audio transcription, OCR, and image captioning.

## Models

- **Whisper**: base variant (~140MB) - downloaded at build time
- **Tesseract**: System package for OCR
- **EasyOCR**: Fallback OCR with better accuracy
- **BLIP**: Image captioning (Salesforce/blip-image-captioning-base)

## Endpoints

### POST /transcribe
Transcribe audio/video to text.

```json
{
  "url_or_base64": "https://example.com/audio.mp3",
  "type": "url"
}
```

Response:
```json
{
  "text": "Hello, this is a transcription...",
  "segments": [
    {"start": 0.0, "end": 2.5, "text": "Hello, this is"},
    {"start": 2.5, "end": 5.0, "text": "a transcription"}
  ]
}
```

### POST /ocr
Extract text from image.

```json
{
  "image_base64": "iVBORw0KGgoAAAANSUhEUg..."
}
```

Response:
```json
{
  "text": "Extracted text content",
  "confidence": 0.95
}
```

### POST /caption
Generate caption for image.

```json
{
  "image_base64": "iVBORw0KGgoAAAANSUhEUg..."
}
```

Response:
```json
{
  "caption": "A person sitting at a desk with a laptop"
}
```

### GET /health
Health check (requires auth).

## Authentication

All endpoints require `X-Worker-Token` header with the shared `WORKER_SECRET`.

## Libraries

- openai-whisper - Audio transcription
- pytesseract - OCR (Tesseract wrapper)
- easyocr - Deep learning OCR
- transformers - BLIP image captioning
- Pillow - Image processing
- ffmpeg - Audio processing

## Build Time

~5-8 minutes (Whisper + EasyOCR download)

## RAM Usage

~1-2GB (Whisper base + EasyOCR)
