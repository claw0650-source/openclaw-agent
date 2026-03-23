#!/bin/bash
set -e

echo "Starting Ollama (internal port 11434)..."
echo "RAM: $(free -h | grep Mem | awk '{print $2}')"
echo "Model: qwen2.5:7b-instruct-q4_K_M"

# Start Ollama in background
ollama serve &

# Wait for Ollama to be ready
echo "Waiting for Ollama..."
for i in $(seq 1 30); do
    if curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "Ollama ready."
        break
    fi
    sleep 2
done

# Start auth proxy on port 7860
echo "Starting auth proxy on port 7860..."
exec uvicorn auth_proxy:app --host 0.0.0.0 --port 7860
