FROM ollama/ollama:latest

WORKDIR /app

# Performance tuning for 16GB HF CPU
ENV OLLAMA_HOST=0.0.0.0:11434
ENV OLLAMA_KEEP_ALIVE=24h
ENV OLLAMA_NUM_PARALLEL=2
ENV OLLAMA_MAX_LOADED_MODELS=1
ENV OLLAMA_FLASH_ATTENTION=1

# Install Python for auth proxy
RUN apt-get update && apt-get install -y python3 python3-pip curl && \
    pip3 install --no-cache-dir fastapi uvicorn httpx --break-system-packages && \
    rm -rf /var/lib/apt/lists/*

# Pull model during build â cached in image layer
RUN ollama serve & \
    OLLAMA_PID=$! && \
    sleep 8 && \
    echo "Pulling qwen2.5:7b-instruct-q4_K_M..." && \
    ollama pull qwen2.5:7b-instruct-q4_K_M && \
    echo "Model pulled successfully" && \
    kill $OLLAMA_PID && \
    wait $OLLAMA_PID 2>/dev/null || true

COPY auth_proxy.py /app/auth_proxy.py
COPY start.sh /app/start.sh
RUN chmod +x /app/start.sh

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:7860/health || exit 1

ENTRYPOINT []
CMD ["/bin/bash", "/app/start.sh"]
