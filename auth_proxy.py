"""
Auth proxy: sits on port 7860, checks X-Worker-Token, forwards to Ollama on 11434.
"""
import os, time, httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI()
WORKER_SECRET = os.environ.get("WORKER_SECRET", "")
OLLAMA = "http://localhost:11434"
START_TIME = time.time()

def check_auth(request: Request):
    if WORKER_SECRET and request.headers.get("X-Worker-Token", "") != WORKER_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")

@app.get("/health")
async def health(request: Request):
    check_auth(request)
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(f"{OLLAMA}/api/tags")
            models = [m["name"] for m in r.json().get("models", [])]
    except Exception:
        models = []
    return {"status": "ok", "uptime": int(time.time() - START_TIME), "models": models}

@app.get("/v1/models")
async def models(request: Request):
    check_auth(request)
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{OLLAMA}/v1/models")
    return JSONResponse(r.json(), status_code=r.status_code)

@app.post("/v1/chat/completions")
async def chat(request: Request):
    check_auth(request)
    body = await request.body()
    async with httpx.AsyncClient(timeout=300) as c:
        r = await c.post(f"{OLLAMA}/v1/chat/completions",
                         content=body,
                         headers={"Content-Type": "application/json"})
    return JSONResponse(r.json(), status_code=r.status_code)

@app.api_route("/{path:path}", methods=["GET","POST","PUT","DELETE"])
async def passthrough(request: Request, path: str):
    check_auth(request)
    body = await request.body()
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.request(request.method, f"{OLLAMA}/{path}",
                            content=body, headers={"Content-Type": "application/json"})
    return JSONResponse(r.json(), status_code=r.status_code)
