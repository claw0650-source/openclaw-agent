"""
Media Worker - FastAPI service for transcription, OCR, and image captioning
Models: Whisper (base), Tesseract, EasyOCR
"""

import os
import time
import logging
import base64
import io
import tempfile
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import httpx

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Media Worker", version="1.0.0")

# Global model references
whisper_model = None
easyocr_reader = None


def load_whisper_model():
    """Load Whisper model."""
    global whisper_model
    try:
        import whisper
        whisper_model = whisper.load_model("base")
        logger.info("Whisper model loaded")
    except Exception as e:
        logger.error(f"Failed to load Whisper: {e}")


def load_easyocr():
    """Load EasyOCR reader."""
    global easyocr_reader
    try:
        import easyocr
        easyocr_reader = easyocr.Reader(['en'], gpu=False)
        logger.info("EasyOCR loaded")
    except Exception as e:
        logger.error(f"Failed to load EasyOCR: {e}")


@app.on_event("startup")
async def startup():
    app.state.start_time = time.time()
    # Load models in background (non-blocking)
    import threading
    threading.Thread(target=load_whisper_model, daemon=True).start()
    threading.Thread(target=load_easyocr, daemon=True).start()


# Auth middleware
WORKER_SECRET = os.environ.get("WORKER_SECRET", "")


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    start_time = time.time()
    
    if request.method == "OPTIONS":
        return await call_next(request)
    
    token = request.headers.get("X-Worker-Token", "")
    if token != WORKER_SECRET:
        return JSONResponse(
            status_code=403,
            content={"error": "Unauthorized", "message": "Invalid or missing X-Worker-Token"}
        )
    
    response = await call_next(request)
    
    duration = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} - {response.status_code} - {duration:.3f}s")
    
    return response


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "media-worker",
        "models": {
            "whisper": "base" if whisper_model else "loading",
            "tesseract": "available",
            "easyocr": "loaded" if easyocr_reader else "loading"
        },
        "uptime_seconds": int(time.time() - app.state.start_time)
    }


def decode_base64_image(base64_str: str) -> bytes:
    """Decode base64 image string."""
    if "," in base64_str:
        base64_str = base64_str.split(",")[1]
    return base64.b64decode(base64_str)


async def download_audio(url: str) -> bytes:
    """Download audio from URL."""
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.content


@app.post("/transcribe")
async def transcribe(payload: dict):
    """
    Transcribe audio/video to text.
    
    Args:
        url_or_base64: URL to audio file or base64-encoded audio
        type: "url" or "base64"
    
    Returns:
        {text: str, segments: [{start: float, end: float, text: str}]}
    """
    url_or_base64 = payload.get("url_or_base64")
    media_type = payload.get("type", "url")
    
    if not url_or_base64:
        raise HTTPException(status_code=400, detail="Missing 'url_or_base64' in payload")
    
    if whisper_model is None:
        raise HTTPException(status_code=503, detail="Whisper model not loaded")
    
    try:
        import whisper
        import tempfile
        
        # Get audio data
        if media_type == "url":
            audio_data = await download_audio(url_or_base64)
        else:
            audio_data = decode_base64_image(url_or_base64)
        
        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(audio_data)
            temp_path = f.name
        
        try:
            # Transcribe
            result = whisper_model.transcribe(temp_path)
            
            segments = [
                {
                    "start": float(seg["start"]),
                    "end": float(seg["end"]),
                    "text": seg["text"].strip()
                }
                for seg in result.get("segments", [])
            ]
            
            return {
                "text": result.get("text", "").strip(),
                "segments": segments
            }
            
        finally:
            try:
                os.unlink(temp_path)
            except:
                pass
                
    except Exception as e:
        logger.error(f"Transcribe failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ocr")
async def ocr(payload: dict):
    """
    Extract text from image.
    
    Args:
        image_base64: Base64-encoded image
    
    Returns:
        {text: str, confidence: float}
    """
    image_base64 = payload.get("image_base64")
    
    if not image_base64:
        raise HTTPException(status_code=400, detail="Missing 'image_base64' in payload")
    
    try:
        import pytesseract
        from PIL import Image
        
        # Decode image
        image_data = decode_base64_image(image_base64)
        image = Image.open(io.BytesIO(image_data))
        
        # Try EasyOCR first (better accuracy)
        if easyocr_reader:
            try:
                results = easyocr_reader.readtext(image_data)
                text = " ".join([r[1] for r in results])
                confidence = sum([r[2] for r in results]) / len(results) if results else 0.0
                return {"text": text, "confidence": round(confidence, 3)}
            except Exception as e:
                logger.warning(f"EasyOCR failed, falling back to Tesseract: {e}")
        
        # Fallback to Tesseract
        text = pytesseract.image_to_string(image)
        
        # Estimate confidence (Tesseract doesn't provide per-char confidence easily)
        confidence = 0.8 if text.strip() else 0.0
        
        return {"text": text.strip(), "confidence": confidence}
        
    except Exception as e:
        logger.error(f"OCR failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/caption")
async def caption(payload: dict):
    """
    Generate caption for image.
    
    Args:
        image_base64: Base64-encoded image
    
    Returns:
        {caption: str}
    """
    image_base64 = payload.get("image_base64")
    
    if not image_base64:
        raise HTTPException(status_code=400, detail="Missing 'image_base64' in payload")
    
    try:
        from transformers import BlipProcessor, BlipForConditionalGeneration
        from PIL import Image
        import torch
        
        # Decode image
        image_data = decode_base64_image(image_base64)
        image = Image.open(io.BytesIO(image_data)).convert("RGB")
        
        # Load model (cached after first use)
        processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
        model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base")
        
        # Generate caption
        inputs = processor(image, return_tensors="pt")
        outputs = model.generate(**inputs, max_new_tokens=50)
        caption = processor.decode(outputs[0], skip_special_tokens=True)
        
        return {"caption": caption}
        
    except ImportError:
        # Fallback: use OCR as basic caption
        try:
            import pytesseract
            from PIL import Image
            
            image_data = decode_base64_image(image_base64)
            image = Image.open(io.BytesIO(image_data))
            text = pytesseract.image_to_string(image)
            
            return {"caption": f"Image contains text: {text.strip()[:200]}"}
            
        except Exception as e:
            logger.error(f"Caption fallback failed: {e}")
            return {"caption": "Image analysis unavailable"}
            
    except Exception as e:
        logger.error(f"Caption failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
