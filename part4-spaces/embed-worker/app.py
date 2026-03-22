"""
Embed Worker - FastAPI service for embeddings, reranking, and clustering
Model: all-MiniLM-L6-v2 (loaded once at startup via lifespan)
"""

import os
import time
import logging
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global model reference
model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load model at startup (not per-request)."""
    global model
    logger.info("Loading sentence-transformers model...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    logger.info("Model loaded successfully")
    yield
    # Cleanup on shutdown
    global model
    model = None


app = FastAPI(title="Embed Worker", version="1.0.0", lifespan=lifespan)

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
        "service": "embed-worker",
        "model": "all-MiniLM-L6-v2",
        "uptime_seconds": int(time.time() - app.state.start_time)
    }


@app.on_event("startup")
async def startup():
    app.state.start_time = time.time()


@app.post("/embed")
async def embed(payload: dict):
    """
    Generate embeddings for texts.
    
    Args:
        texts: List of text strings
    
    Returns:
        {embeddings: [[float, ...], ...]}
    """
    texts = payload.get("texts", [])
    
    if not texts:
        raise HTTPException(status_code=400, detail="Missing 'texts' in payload")
    
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
        return {"embeddings": embeddings.tolist()}
    except Exception as e:
        logger.error(f"Embed failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/rerank")
async def rerank(payload: dict):
    """
    Rerank documents by relevance to query.
    
    Args:
        query: Query string
        documents: List of document strings
    
    Returns:
        {scores: [float, ...], ranked: [str, ...], indices: [int, ...]}
    """
    query = payload.get("query")
    documents = payload.get("documents", [])
    
    if not query:
        raise HTTPException(status_code=400, detail="Missing 'query' in payload")
    
    if not documents:
        raise HTTPException(status_code=400, detail="Missing 'documents' in payload")
    
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        # Encode query and documents
        query_embedding = model.encode([query], convert_to_numpy=True, normalize_embeddings=True)[0]
        doc_embeddings = model.encode(documents, convert_to_numpy=True, normalize_embeddings=True)
        
        # Calculate cosine similarity
        scores = np.dot(doc_embeddings, query_embedding)
        
        # Sort by score (descending)
        indices = np.argsort(scores)[::-1]
        
        ranked_docs = [documents[i] for i in indices]
        ranked_scores = [float(scores[i]) for i in indices]
        
        return {
            "scores": ranked_scores,
            "ranked": ranked_docs,
            "indices": indices.tolist()
        }
    except Exception as e:
        logger.error(f"Rerank failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/cluster")
async def cluster(payload: dict):
    """
    Cluster texts into groups.
    
    Args:
        texts: List of text strings
        n_clusters: Number of clusters
    
    Returns:
        {clusters: {str: [str, ...]}, labels: [int, ...]}
    """
    texts = payload.get("texts", [])
    n_clusters = payload.get("n_clusters", 3)
    
    if not texts:
        raise HTTPException(status_code=400, detail="Missing 'texts' in payload")
    
    if len(texts) < n_clusters:
        raise HTTPException(status_code=400, detail=f"Need at least {n_clusters} texts for {n_clusters} clusters")
    
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        # Encode texts
        embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
        
        # Cluster using KMeans
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = kmeans.fit_predict(embeddings)
        
        # Group texts by cluster
        clusters = {}
        for i, label in enumerate(labels):
            cluster_key = f"cluster_{int(label)}"
            if cluster_key not in clusters:
                clusters[cluster_key] = []
            clusters[cluster_key].append(texts[i])
        
        return {
            "clusters": clusters,
            "labels": labels.tolist(),
            "n_clusters": n_clusters
        }
    except Exception as e:
        logger.error(f"Cluster failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
