"""
{{SPACE_NAME}} - OpenClaw HF Worker Space
Type: {{SPACE_TYPE}}
Description: {{DESCRIPTION}}
Endpoints: {{ENDPOINTS}}
"""

import os
import time
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI(title="{{SPACE_NAME}}", description="{{DESCRIPTION}}")

WORKER_TOKEN = os.environ.get("WORKER_SECRET", "")

def _check_token(request: Request):
    if WORKER_TOKEN:
        token = request.headers.get("X-Worker-Token", "")
        if token != WORKER_TOKEN:
            raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/health")
def health():
    return {"status": "ok", "space": "{{SPACE_NAME}}", "type": "{{SPACE_TYPE}}"}


@app.post("/process")
async def process(request: Request):
    _check_token(request)
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    if not body:
        raise HTTPException(status_code=400, detail="Empty request body")

    # Validate payload size (OOM safety - reject > 10MB)
    raw = await request.body()
    if len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Payload too large")

    start = time.time()
    # TODO: implement {{SPACE_TYPE}} logic here
    result = {"result": body, "status": "ok", "latency_ms": round((time.time() - start) * 1000, 2)}
    return JSONResponse(result)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)
