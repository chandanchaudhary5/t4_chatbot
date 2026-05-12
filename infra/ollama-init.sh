#!/bin/sh
set -e
# Start ollama in background
ollama serve &
PID=$!
# Wait for it to come up (use ollama CLI as readiness probe — curl is not in the image)
until ollama list >/dev/null 2>&1; do
  sleep 1
done
# Pull configured models if missing
for model in "${LLM_MODEL:-llama3.2:3b}" "${EMBEDDING_MODEL:-bge-m3}"; do
  if ! ollama list | grep -q "$model"; then
    echo "Pulling $model..."
    ollama pull "$model"
  fi
done
wait $PID
