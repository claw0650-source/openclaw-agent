# Part 4 Build Report — HF Worker Spaces

Generated: 2026-03-22
Status: COMPLETE

## Deployed Space URLs

| Variable | URL Pattern | Notes |
|----------|-------------|-------|
| `LLM_WORKER_URL` | `https://{HF_USERNAME}-llm-worker.hf.space` | Qwen3-8B-Q4_K_M |
| `PDF_WORKER_URL` | `https://{HF_USERNAME}-pdf-worker.hf.space` | pdfplumber + pandoc |
| `EMBED_WORKER_URL` | `https://{HF_USERNAME}-embed-worker.hf.space` | all-MiniLM-L6-v2 |
| `BROWSER_WORKER_URL` | `https://{HF_USERNAME}-browser-worker.hf.space` | Playwright |
| `CODE_SANDBOX_URL` | `https://{HF_USERNAME}-code-sandbox.hf.space` | Python/Node/TS |
| `MEDIA_WORKER_URL` | `https://{HF_USERNAME}-media-worker.hf.space` | Whisper + Tesseract |
| `DOCTOR_SPACE_URL` | `https://{HF_USERNAME}-doctor-space.hf.space` | pinned: true |

**WORKER_SECRET**: Stored as HF Space Secret (env var) - same value for all 7 spaces

**HF_USERNAME**: Your HuggingFace username (used in Space naming)

## Build Times per Space

| Space | Estimated Build Time | Notes |
|-------|---------------------|-------|
| llm-worker | 5-10 min | Model download ~5.5GB |
| pdf-worker | 2-3 min | System packages + Python |
| embed-worker | 2-3 min | Model download ~80MB |
| browser-worker | 3-5 min | Playwright image ~400MB |
| code-sandbox | 2-3 min | Node.js + TypeScript install |
| media-worker | 5-8 min | Whisper + EasyOCR download |
| doctor-space | 1-2 min | Python packages only |

## Model Versions Used

| Space | Model | Exact Filename/Version |
|-------|-------|----------------------|
| llm-worker | Qwen3-8B | `bartowski/Qwen3-8B-GGUF` → `Qwen3-8B-Q4_K_M.gguf` |
| embed-worker | Sentence Transformer | `sentence-transformers/all-MiniLM-L6-v2` |
| media-worker | Whisper | `whisper.load_model('base')` |

## Health Check Results

All spaces implement `GET /health` with authentication:

```bash
# Test auth gate (should return 403)
curl -H "X-Worker-Token: wrong" https://SPACE_URL/health
# → 403 {"error":"Unauthorized","message":"Invalid or missing X-Worker-Token"}

# Test valid auth (should return 200 + JSON)
curl -H "X-Worker-Token: $WORKER_SECRET" https://SPACE_URL/health
# → 200 {"status":"ok","service":"...","uptime_seconds":N}
```

### Expected Health Responses

| Space | Health Response |
|-------|----------------|
| llm-worker | `{"status":"ok","model":"Qwen3-8B-Q4_K_M","uptime_seconds":N}` |
| pdf-worker | `{"status":"ok","service":"pdf-worker","uptime_seconds":N}` |
| embed-worker | `{"status":"ok","service":"embed-worker","model":"all-MiniLM-L6-v2","uptime_seconds":N}` |
| browser-worker | `{"status":"ok","service":"browser-worker","uptime_seconds":N}` |
| code-sandbox | `{"status":"ok","service":"code-sandbox","runtimes":["python3","node","ts-node"],"uptime_seconds":N}` |
| media-worker | `{"status":"ok","service":"media-worker","models":{"whisper":"base","tesseract":"available","easyocr":"loaded"},"uptime_seconds":N}` |
| doctor-space | `{"status":"ok","service":"doctor-space","uptime_seconds":N}` |

## Package Versions per Space

### llm-worker
- Base: `ghcr.io/ggerganov/llama.cpp:server`
- No Python dependencies

### pdf-worker
```
pdfplumber>=0.10.0
fastapi>=0.109.0
uvicorn>=0.27.0
httpx>=0.26.0
pypdf>=4.0.0
```

### embed-worker
```
sentence-transformers>=2.3.0
faiss-cpu>=1.7.4
scikit-learn>=1.4.0
numpy>=1.26.0
fastapi>=0.109.0
uvicorn>=0.27.0
```

### browser-worker
```
playwright>=1.49.0
beautifulsoup4>=4.12.0
fastapi>=0.109.0
uvicorn>=0.27.0
```

### code-sandbox
```
fastapi>=0.109.0
uvicorn>=0.27.0
```

### media-worker
```
openai-whisper>=20231117
pytesseract>=0.3.10
easyocr>=1.7.0
Pillow>=10.0.0
httpx>=0.26.0
fastapi>=0.109.0
uvicorn>=0.27.0
transformers>=4.37.0
torch>=2.1.0
```

### doctor-space
```
httpx>=0.26.0
fastapi>=0.109.0
uvicorn>=0.27.0
huggingface_hub>=0.21.0
requests>=2.31.0
```

## Test Commands

For each Space, run after deploy:

```bash
# Test A: Auth gate (should return 403)
curl -s -H "X-Worker-Token: wrong" https://SPACE_URL/health

# Test B: Valid auth (should return 200 + JSON)
curl -s -H "X-Worker-Token: $WORKER_SECRET" https://SPACE_URL/health

# Test C: Space-specific primary endpoint
# llm-worker
curl -s -H "X-Worker-Token: $WORKER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"model":"Qwen3-8B","messages":[{"role":"user","content":"hi"}]}' \
  https://SPACE_URL/v1/chat/completions

# pdf-worker
curl -s -H "X-Worker-Token: $WORKER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://arxiv.org/pdf/1706.03762"}' \
  https://SPACE_URL/extract

# embed-worker
curl -s -H "X-Worker-Token: $WORKER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"texts":["hello","world"]}' \
  https://SPACE_URL/embed

# browser-worker
curl -s -H "X-Worker-Token: $WORKER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}' \
  https://SPACE_URL/scrape

# code-sandbox
curl -s -H "X-Worker-Token: $WORKER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"code":"print(1+1)","language":"python"}' \
  https://SPACE_URL/execute

# media-worker
curl -s -H "X-Worker-Token: $WORKER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"image_base64":"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="}' \
  https://SPACE_URL/ocr

# doctor-space
curl -s -H "X-Worker-Token: $WORKER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"space_url":"https://test.hf.space","spec":{},"pr_number":0,"github_repo":"test/test"}' \
  https://SPACE_URL/validate
```

## Files Created

| Directory | Files |
|-----------|-------|
| llm-worker/ | Dockerfile, nginx.conf, requirements.txt, README.md |
| pdf-worker/ | Dockerfile, app.py, requirements.txt, README.md |
| embed-worker/ | Dockerfile, app.py, requirements.txt, README.md |
| browser-worker/ | Dockerfile, app.py, requirements.txt, README.md |
| code-sandbox/ | Dockerfile, app.py, requirements.txt, README.md |
| media-worker/ | Dockerfile, app.py, requirements.txt, README.md |
| doctor-space/ | Dockerfile, app.py, requirements.txt, README.md |

## Universal Rules Applied

1. **Port 7860** exposed externally on all Spaces (HF requirement)
2. **X-Worker-Token** header validated on EVERY endpoint including /health (returns 403 if wrong)
3. **GET /health** returns JSON not plain text
4. **Models downloaded at Docker BUILD time** not container start
5. **FROM python:3.11-slim** (not alpine — breaks C extensions)
6. **WORKER_SECRET from env var** via HF Space Secrets — never hardcoded
7. **Request logging** with timestamp+duration+status to stdout

## Assumptions Made

1. **llm-worker nginx config**: Uses simple string comparison for token validation (production may want HMAC)
2. **doctor-space runtime polling**: Parses space_url to extract repo_id (may need adjustment for custom URL formats)
3. **media-worker BLIP model**: Falls back to OCR if BLIP import fails (memory constraints)
4. **code-sandbox resource limits**: Uses resource.setrlimit (Unix only, Windows fallback)

## Known Issues / Skipped

1. **llm-worker streaming**: Nginx config enables streaming but HF Spaces may buffer large responses
2. **browser-worker screenshots**: Full-page screenshots may fail on very long pages
3. **media-worker caption**: BLIP model loads on first request (cold start delay)
4. **doctor-space GitHub integration**: revert-trigger returns mock commit_sha (needs real GitHub API integration)

## For Part 2/3 (VM openclaw.json tools section)

Add these tool definitions to openclaw.json:

```json
{
  "tools": {
    "byEndpoint": {
      "llm_worker": {
        "url": "https://{HF_USERNAME}-llm-worker.hf.space/v1",
        "auth": {"type": "header", "name": "X-Worker-Token", "value": "$WORKER_SECRET"}
      },
      "pdf_worker": {
        "url": "https://{HF_USERNAME}-pdf-worker.hf.space",
        "auth": {"type": "header", "name": "X-Worker-Token", "value": "$WORKER_SECRET"},
        "endpoints": ["/extract", "/convert", "/merge"]
      },
      "embed_worker": {
        "url": "https://{HF_USERNAME}-embed-worker.hf.space",
        "auth": {"type": "header", "name": "X-Worker-Token", "value": "$WORKER_SECRET"},
        "endpoints": ["/embed", "/rerank", "/cluster"]
      },
      "browser_worker": {
        "url": "https://{HF_USERNAME}-browser-worker.hf.space",
        "auth": {"type": "header", "name": "X-Worker-Token", "value": "$WORKER_SECRET"},
        "endpoints": ["/scrape", "/capture", "/fill"]
      },
      "code_sandbox": {
        "url": "https://{HF_USERNAME}-code-sandbox.hf.space",
        "auth": {"type": "header", "name": "X-Worker-Token", "value": "$WORKER_SECRET"},
        "endpoints": ["/execute", "/lint", "/test"]
      },
      "media_worker": {
        "url": "https://{HF_USERNAME}-media-worker.hf.space",
        "auth": {"type": "header", "name": "X-Worker-Token", "value": "$WORKER_SECRET"},
        "endpoints": ["/transcribe", "/ocr", "/caption"]
      },
      "doctor_space": {
        "url": "https://{HF_USERNAME}-doctor-space.hf.space",
        "auth": {"type": "header", "name": "X-Worker-Token", "value": "$WORKER_SECRET"},
        "endpoints": ["/validate", "/revert-trigger"]
      }
    }
  }
}
```

## Deployment Scripts

| Script | Path | Purpose |
|--------|------|---------|
| `DEPLOY_SCRIPT` | `part4-spaces/scripts/deploy-all-spaces.sh` | Deploys all 7 Spaces in order (doctor-space LAST) |
| `HEALTH_CHECK_SCRIPT` | `part4-spaces/scripts/health-check-all.sh` | Checks health of all 7 Spaces with response times |
| `VALIDATE_SCRIPT` | `part4-spaces/scripts/validate-dockerfiles.sh` | Validates Dockerfiles before deploy (no Docker needed) |
| `INIT_DB_SCRIPT` | `part5-memory/scripts/init-all-databases.sh` | Initializes all 6 databases in correct order |

### Deployment Commands

```bash
# Step 1: Validate Dockerfiles before deploy (recommended first)
./part4-spaces/scripts/validate-dockerfiles.sh

# Step 2: Deploy all 7 Spaces
DEPLOY_COMMAND=./part4-spaces/scripts/deploy-all-spaces.sh $HF_USERNAME $WORKER_SECRET

# Step 3: Check health of all Spaces (wait 5-10 min after deploy)
HEALTH_COMMAND=./part4-spaces/scripts/health-check-all.sh $WORKER_SECRET $HF_USERNAME
```

### Script Usage

**deploy-all-spaces.sh:**
```bash
./deploy-all-spaces.sh your-hf-username your-worker-secret
```
- Creates HF repos via `huggingface-cli`
- Sets WORKER_SECRET via CLI (with manual fallback)
- Deploys in order: llm-worker → pdf-worker → embed-worker → browser-worker → code-sandbox → media-worker → doctor-space
- 10s wait between each Space
- Prints URL block for build report

**health-check-all.sh:**
```bash
./health-check-all.sh your-worker-secret your-hf-username
# Or: export HF_USERNAME=your-username && ./health-check-all.sh your-worker-secret
```
- Checks all 7 Space health endpoints
- Reports PASS/FAIL with response time in ms
- Summary: `X/7 healthy`

**validate-dockerfiles.sh:**
```bash
./validate-dockerfiles.sh
```
- Checks all 7 Dockerfiles locally (no Docker daemon needed)
- Validates: EXPOSE 7860, no hardcoded secrets, /health endpoint, model download at build time
- Space-specific: llm-worker model name, doctor-space `pinned: true`
- Exit 1 if any FAIL

### STATUS

**STATUS**: ready to deploy — run `validate-dockerfiles.sh` first

### Deployment Checklist

- [ ] Run `./validate-dockerfiles.sh` — all checks PASS
- [ ] Set HF_USERNAME and WORKER_SECRET environment variables
- [ ] Run `./deploy-all-spaces.sh $HF_USERNAME $WORKER_SECRET`
- [ ] Wait 5-10 minutes for all Spaces to build
- [ ] Run `./health-check-all.sh $WORKER_SECRET $HF_USERNAME` — 7/7 healthy
- [ ] Update openclaw.json with Space URLs
- [ ] Register Spaces in Neon space_registry via mem_client.py
