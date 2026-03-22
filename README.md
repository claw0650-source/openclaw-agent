---
title: LLM Worker (Qwen3-8B)
emoji: 🤖
colorFrom: blue
colorTo: purple
sdk: docker
pinned: false
license: mit
---

# LLM Worker Space

OpenAI-compatible LLM endpoint running Qwen3-8B-Q4_K_M via llama.cpp.

## Endpoints

- `POST /v1/chat/completions` - Chat completions (OpenAI-compatible)
- `POST /v1/completions` - Text completions (OpenAI-compatible)
- `GET /v1/models` - List available models
- `GET /health` - Health check (requires auth)

## Authentication

All endpoints require `X-Worker-Token` header with the shared `WORKER_SECRET`.

```bash
curl -H "X-Worker-Token: $WORKER_SECRET" https://your-llm-worker.hf.space/health
```

## Model

- **Model**: Qwen3-8B-Q4_K_M.gguf
- **Context**: 32768 tokens
- **Quantization**: Q4_K_M (4-bit)

## Environment Variables

- `WORKER_SECRET` - Shared authentication token (HF Space Secret)

## Usage Example

```bash
curl -H "X-Worker-Token: $WORKER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"model":"Qwen3-8B","messages":[{"role":"user","content":"Hello!"}]}' \
  https://your-llm-worker.hf.space/v1/chat/completions
```

## Build Time

~5-10 minutes (model download ~5.5GB)

## RAM Usage

~8GB during inference
