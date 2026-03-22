---
title: Browser Worker
emoji: 🌐
colorFrom: yellow
colorTo: orange
sdk: docker
pinned: false
license: mit
---

# Browser Worker Space

Web scraping, screenshot capture, and form filling using Playwright.

## Base Image

- mcr.microsoft.com/playwright/python:v1.49.0-jammy
- Includes Chromium with all dependencies

## Endpoints

### POST /scrape
Scrape content from a URL.

```json
{
  "url": "https://example.com",
  "selector": ".article-content"  // optional
}
```

Response:
```json
{
  "html": "...",
  "text": "...",
  "links": ["https://...", ...]
}
```

### POST /capture
Capture screenshot of a URL.

```json
{
  "url": "https://example.com"
}
```

Response:
```json
{
  "screenshot_base64": "iVBORw0KGgoAAAANSUhEUg..."
}
```

### POST /fill
Fill form fields on a page.

```json
{
  "url": "https://example.com/login",
  "fields": {
    "#username": "user123",
    "#password": "pass456"
  }
}
```

Response:
```json
{
  "success": true,
  "final_url": "https://example.com/dashboard"
}
```

### GET /health
Health check (requires auth).

## Authentication

All endpoints require `X-Worker-Token` header with the shared `WORKER_SECRET`.

## Libraries

- playwright - Browser automation
- beautifulsoup4 - HTML parsing

## Build Time

~3-5 minutes (Playwright image ~400MB)

## RAM Usage

~400-600MB (Chromium)

## Notes

- Uses `--no-sandbox` flag (required in Docker)
- 30s timeout for page loads
- Full-page screenshots by default
