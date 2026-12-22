
#!/bin/bash
set -e

echo "Starting Ollama..."

ollama serve &

until curl -s http://127.0.0.1:11434/api/tags >/dev/null; do
    sleep 2
done

echo "Checking TinyLlama model..."

if ! ollama list | grep -q "tinyllama:latest"; then
    ollama pull tinyllama:latest
fi

echo "Starting Flask application..."

exec gunicorn --workers 1 --threads 2 --timeout 300 --bind 0.0.0.0:${PORT:-10000} app1:app
