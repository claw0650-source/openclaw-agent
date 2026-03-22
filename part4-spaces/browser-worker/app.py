"""
Browser Worker - FastAPI service for web scraping, screenshots, and form filling
Uses Playwright with Chromium (--no-sandbox for Docker)
"""

import os
import time
import logging
import base64
import io
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Browser Worker", version="1.0.0")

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
        "service": "browser-worker",
        "uptime_seconds": int(time.time() - app.state.start_time)
    }


@app.on_event("startup")
async def startup():
    app.state.start_time = time.time()


async def launch_browser(playwright):
    """Launch browser with --no-sandbox for Docker."""
    return await playwright.chromium.launch(
        headless=True,
        args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"]
    )


@app.post("/scrape")
async def scrape(payload: dict):
    """
    Scrape content from a URL.
    
    Args:
        url: URL to scrape
        selector: Optional CSS selector to extract specific content
    
    Returns:
        {html: str, text: str, links: [str, ...]}
    """
    url = payload.get("url")
    selector = payload.get("selector")
    
    if not url:
        raise HTTPException(status_code=400, detail="Missing 'url' in payload")
    
    try:
        async with async_playwright() as p:
            browser = await launch_browser(p)
            page = await browser.new_page()
            
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                
                # Get full HTML
                html = await page.content()
                
                # If selector provided, extract specific content
                if selector:
                    element = await page.query_selector(selector)
                    if element:
                        html = await element.inner_html()
                    else:
                        html = ""
                
                # Parse with BeautifulSoup
                soup = BeautifulSoup(html, "html.parser")
                text = soup.get_text(separator=" ", strip=True)
                
                # Extract links
                links = []
                for link in soup.find_all("a", href=True):
                    href = link["href"]
                    if href.startswith("http"):
                        links.append(href)
                
                await browser.close()
                
                return {
                    "html": html,
                    "text": text,
                    "links": links[:50]  # Limit to 50 links
                }
                
            except PlaywrightTimeout:
                await browser.close()
                raise HTTPException(status_code=500, detail="Page load timeout (30s)")
            except Exception as e:
                await browser.close()
                raise HTTPException(status_code=500, detail=str(e))
                
    except Exception as e:
        logger.error(f"Scrape failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/capture")
async def capture(payload: dict):
    """
    Capture screenshot of a URL.
    
    Args:
        url: URL to capture
    
    Returns:
        {screenshot_base64: str}
    """
    url = payload.get("url")
    
    if not url:
        raise HTTPException(status_code=400, detail="Missing 'url' in payload")
    
    try:
        async with async_playwright() as p:
            browser = await launch_browser(p)
            page = await browser.new_page()
            
            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
                
                # Take screenshot
                screenshot = await page.screenshot(full_page=True)
                
                await browser.close()
                
                # Encode as base64
                screenshot_base64 = base64.b64encode(screenshot).decode()
                
                return {"screenshot_base64": screenshot_base64}
                
            except PlaywrightTimeout:
                await browser.close()
                raise HTTPException(status_code=500, detail="Page load timeout (30s)")
            except Exception as e:
                await browser.close()
                raise HTTPException(status_code=500, detail=str(e))
                
    except Exception as e:
        logger.error(f"Capture failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/fill")
async def fill(payload: dict):
    """
    Fill form fields on a page.
    
    Args:
        url: URL with form
        fields: Dict of {selector: value} to fill
    
    Returns:
        {success: bool, final_url: str}
    """
    url = payload.get("url")
    fields = payload.get("fields", {})
    
    if not url:
        raise HTTPException(status_code=400, detail="Missing 'url' in payload")
    
    if not fields:
        raise HTTPException(status_code=400, detail="Missing 'fields' in payload")
    
    try:
        async with async_playwright() as p:
            browser = await launch_browser(p)
            page = await browser.new_page()
            
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                
                # Fill each field
                for selector, value in fields.items():
                    try:
                        await page.fill(selector, str(value))
                    except Exception as e:
                        logger.warning(f"Failed to fill {selector}: {e}")
                
                # Get final URL (in case of redirects)
                final_url = page.url
                
                await browser.close()
                
                return {
                    "success": True,
                    "final_url": final_url
                }
                
            except PlaywrightTimeout:
                await browser.close()
                raise HTTPException(status_code=500, detail="Page load timeout (30s)")
            except Exception as e:
                await browser.close()
                raise HTTPException(status_code=500, detail=str(e))
                
    except Exception as e:
        logger.error(f"Fill failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
