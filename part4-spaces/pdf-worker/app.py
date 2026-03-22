"""
PDF Worker - FastAPI service for PDF operations
Endpoints: /extract, /convert, /merge, /health
"""

import os
import io
import time
import logging
import httpx
import pdfplumber
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pathlib import Path
import subprocess
import base64

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="PDF Worker", version="1.0.0")

# Auth middleware
WORKER_SECRET = os.environ.get("WORKER_SECRET", "")

@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    start_time = time.time()
    
    # Skip auth for OPTIONS (CORS preflight)
    if request.method == "OPTIONS":
        return await call_next(request)
    
    # Check X-Worker-Token header
    token = request.headers.get("X-Worker-Token", "")
    if token != WORKER_SECRET:
        return JSONResponse(
            status_code=403,
            content={"error": "Unauthorized", "message": "Invalid or missing X-Worker-Token"}
        )
    
    response = await call_next(request)
    
    # Log request
    duration = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} - {response.status_code} - {duration:.3f}s")
    
    return response


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "pdf-worker", "uptime_seconds": int(time.time() - app.state.start_time)}


@app.on_event("startup")
async def startup():
    app.state.start_time = time.time()


@app.post("/extract")
async def extract_pdf(payload: dict):
    """
    Extract text and tables from a PDF.
    
    Args:
        url: PDF URL to extract from
        pages: Optional list of page numbers (1-indexed), or "all"
    
    Returns:
        {text: str, tables: list, metadata: dict}
    """
    url = payload.get("url")
    pages = payload.get("pages", "all")
    
    if not url:
        raise HTTPException(status_code=400, detail="Missing 'url' in payload")
    
    try:
        # Download PDF
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.get(url)
            response.raise_for_status()
        
        pdf_data = io.BytesIO(response.content)
        
        result = {"text": "", "tables": [], "metadata": {}}
        
        with pdfplumber.open(pdf_data) as pdf:
            result["metadata"] = {
                "pages": len(pdf.pages),
                "metadata": pdf.metadata or {}
            }
            
            # Determine which pages to process
            if pages == "all":
                page_nums = range(len(pdf.pages))
            elif isinstance(pages, list):
                page_nums = [p - 1 for p in pages if 1 <= p <= len(pdf.pages)]
            else:
                page_nums = range(len(pdf.pages))
            
            for page_num in page_nums:
                page = pdf.pages[page_num]
                
                # Extract text
                text = page.extract_text() or ""
                result["text"] += text + "\n"
                
                # Extract tables
                tables = page.extract_tables()
                for table in tables:
                    result["tables"].append(table)
        
        return result
        
    except Exception as e:
        logger.error(f"Extract failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/convert")
async def convert_pdf(payload: dict):
    """
    Convert PDF to another format.
    
    Args:
        url: PDF URL
        target_format: Target format (txt, md, html)
    
    Returns:
        {content: str}
    """
    url = payload.get("url")
    target_format = payload.get("target_format", "txt")
    
    if not url:
        raise HTTPException(status_code=400, detail="Missing 'url' in payload")
    
    try:
        # Download PDF
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.get(url)
            response.raise_for_status()
        
        # Save to temp file
        temp_pdf = Path("/tmp/temp.pdf")
        temp_pdf.write_bytes(response.content)
        
        # Convert using pdftotext or pandoc
        if target_format == "txt":
            result = subprocess.run(
                ["pdftotext", str(temp_pdf), "-"],
                capture_output=True,
                text=True,
                timeout=60
            )
            content = result.stdout
        elif target_format == "md":
            result = subprocess.run(
                ["pandoc", "-f", "pdf", "-t", "markdown", str(temp_pdf)],
                capture_output=True,
                text=True,
                timeout=60
            )
            content = result.stdout
        else:
            # Default to text extraction
            with pdfplumber.open(temp_pdf) as pdf:
                content = ""
                for page in pdf.pages:
                    content += (page.extract_text() or "") + "\n"
        
        temp_pdf.unlink()
        
        return {"content": content}
        
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail="Conversion timeout")
    except Exception as e:
        logger.error(f"Convert failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/merge")
async def merge_pdfs(payload: dict):
    """
    Merge multiple PDFs into one.
    
    Args:
        urls: List of PDF URLs to merge
    
    Returns:
        {merged_pdf_base64: str}
    """
    urls = payload.get("urls", [])
    
    if not urls:
        raise HTTPException(status_code=400, detail="Missing 'urls' in payload")
    
    try:
        # Download all PDFs
        pdf_files = []
        async with httpx.AsyncClient(timeout=60) as client:
            for i, url in enumerate(urls):
                response = await client.get(url)
                response.raise_for_status()
                temp_path = Path(f"/tmp/merge_{i}.pdf")
                temp_path.write_bytes(response.content)
                pdf_files.append(temp_path)
        
        # Merge using pdftk or pypdf
        try:
            # Try pdftk first
            output_path = Path("/tmp/merged.pdf")
            cmd = ["pdftk"] + [str(p) for p in pdf_files] + ["cat", "output", str(output_path)]
            subprocess.run(cmd, timeout=120, check=True)
        except (subprocess.SubprocessError, FileNotFoundError):
            # Fallback to pypdf
            from pypdf import PdfReader, PdfWriter
            
            writer = PdfWriter()
            for pdf_path in pdf_files:
                reader = PdfReader(pdf_path)
                for page in reader.pages:
                    writer.add_page(page)
            
            output_path = Path("/tmp/merged.pdf")
            with open(output_path, "wb") as f:
                writer.write(f)
        
        # Read merged PDF and encode as base64
        merged_data = output_path.read_bytes()
        merged_base64 = base64.b64encode(merged_data).decode()
        
        # Cleanup
        for p in pdf_files:
            p.unlink()
        output_path.unlink()
        
        return {"merged_pdf_base64": merged_base64}
        
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail="Merge timeout")
    except Exception as e:
        logger.error(f"Merge failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
