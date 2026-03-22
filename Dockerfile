# LLM Worker Space - Qwen3-8B via llama.cpp
# HuggingFace Space Dockerfile
# Port 7860 exposed externally, llama-server runs on 8080 with Nginx auth wrapper

FROM ghcr.io/ggerganov/llama.cpp:server

# Set working directory
WORKDIR /app

# Download model at build time (not runtime)
RUN huggingface-cli download bartowski/Qwen3-8B-GGUF Qwen3-8B-Q4_K_M.gguf --local-dir /models

# Install nginx for auth wrapper
RUN apt-get update && apt-get install -y nginx && rm -rf /var/lib/apt/lists/*

# Nginx config - checks X-Worker-Token header before proxying to llama-server
COPY nginx.conf /etc/nginx/nginx.conf

# Expose port 7860 (HF requirement)
EXPOSE 7860

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Start nginx (which proxies to llama-server)
CMD service nginx start && llama-server --model /models/Qwen3-8B-Q4_K_M.gguf --port 8080 --host 0.0.0.0 --ctx-size 32768
