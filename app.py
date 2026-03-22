from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse
import os, httpx, asyncio, json

WORKER_SECRET = os.environ.get("WORKER_SECRET", "")
app = FastAPI()

@app.get("/health")
async def health():
    return {"status": "ok", "model": "Qwen3-8B-Q4_K_M"}

@app.middleware("http")
async def auth(request: Request, call_next):
    if request.url.path == "/health":
        return await call_next(request)
    token = request.headers.get("X-Worker-Token", "")
    if token != WORKER_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return await call_next(request)

@app.post("/v1/chat/completions")
async def chat(request: Request):
    body = await request.json()
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            "http://localhost:8080/v1/chat/completions",
            json=body
        )
    return resp.json()
