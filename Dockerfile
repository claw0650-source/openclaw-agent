FROM python:3.11-slim

RUN apt-get update && apt-get install -y curl cmake build-essential git \
    && rm -rf /var/lib/apt/lists/*

RUN pip install llama-cpp-python huggingface_hub fastapi uvicorn

WORKDIR /app

RUN huggingface-cli download bartowski/Qwen3-8B-GGUF Qwen3-8B-Q4_K_M.gguf \
    --local-dir /models --local-dir-use-symlinks False

COPY app.py .

EXPOSE 7860

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
