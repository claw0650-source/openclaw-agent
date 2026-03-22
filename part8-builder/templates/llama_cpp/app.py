"""
{{SPACE_NAME}} - LLM Worker Space (llama.cpp based)
Type: {{SPACE_TYPE}}
"""
import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI(title="{{SPACE_NAME}}")

WORKER_TOKEN = os.environ.get("WORKER_SECRET", "")


@app.get("/health")
def health():
    return {"status": "ok", "space": "{{SPACE_NAME}}", "type": "{{SPACE_TYPE}}"}


@app.post("/v1/chat/completions")
async def chat(request: Request):
    if WORKER_TOKEN:
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if token != WORKER_TOKEN:
            raise HTTPException(status_code=401, detail="Unauthorized")
    body = await request.json()
    # TODO: implement llama.cpp inference
    return JSONResponse({"error": "not implemented"}, status_code=501)
