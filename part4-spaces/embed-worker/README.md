---
title: Embed Worker
emoji: 🔤
colorFrom: purple
colorTo: pink
sdk: docker
pinned: false
license: mit
---

# Embed Worker Space

Sentence embeddings, semantic reranking, and text clustering.

## Model

- **Model**: all-MiniLM-L6-v2
- **Size**: ~80MB
- **Dimensions**: 384
- **Load time**: ~2s (loaded once at startup)

## Endpoints

### POST /embed
Generate embeddings for texts.

```json
{
  "texts": ["hello world", "goodbye world"]
}
```

Response:
```json
{
  "embeddings": [[0.1, 0.2, ...], [0.3, 0.4, ...]]
}
```

### POST /rerank
Rerank documents by relevance to query.

```json
{
  "query": "machine learning",
  "documents": ["deep learning tutorial", "cooking recipes", "ML basics"]
}
```

Response:
```json
{
  "scores": [0.85, 0.72, 0.31],
  "ranked": ["ML basics", "deep learning tutorial", "cooking recipes"],
  "indices": [2, 0, 1]
}
```

### POST /cluster
Cluster texts into groups.

```json
{
  "texts": ["python code", "java code", "recipe", "cooking tips"],
  "n_clusters": 2
}
```

Response:
```json
{
  "clusters": {
    "cluster_0": ["python code", "java code"],
    "cluster_1": ["recipe", "cooking tips"]
  },
  "labels": [0, 0, 1, 1],
  "n_clusters": 2
}
```

### GET /health
Health check (requires auth).

## Authentication

All endpoints require `X-Worker-Token` header with the shared `WORKER_SECRET`.

## Libraries

- sentence-transformers - Embedding model
- faiss-cpu - Vector similarity search
- scikit-learn - KMeans clustering

## Build Time

~2-3 minutes (model download ~80MB)

## RAM Usage

~500MB typical
