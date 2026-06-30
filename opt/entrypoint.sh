#!/bin/bash
set -eu

# initial delay since backend cannot be up instantly
sleep 3

# Defaults (override via env)
: "${DEV_MODE:=false}"
: "${APP_MODULE:=app.asgi:api_app}" # use python package resolution instead of full path
: "${HOST:=0.0.0.0}"
: "${PORT:=6000}"
: "${WORKERS:=4}"
: "${LOG_LEVEL:=info}"

# Configurable via environment since we need to have the back end available to ourselves
BACKEND_API_URL=${BACKEND_API_URL:-sgc-energy-backend:5001}
API_ENDPOINT="/random-number"
MAX_RETRIES=30
WAIT_SECONDS=3

echo "[entrypoint] Waiting for backend at http://${BACKEND_API_URL}${API_ENDPOINT}..."

i=0
until curl -sf "http://${BACKEND_API_URL}${API_ENDPOINT}" > /dev/null; do
  i=$((i+1))
  if [ "$i" -ge "$MAX_RETRIES" ]; then
    echo "[entrypoint] Backend not available after $MAX_RETRIES retries. Exiting."
    exit 1
  fi
  echo "[entrypoint] Backend not up yet... retry $i/$MAX_RETRIES"
  sleep $WAIT_SECONDS
done

echo "[entrypoint] Backend is available. "

if [ "$DEV_MODE" = "true" ]; then
  echo "[entrypoint] Development mode with hot reload..."
  # Helpful in Docker on some filesystems (optional):
  # export WATCHFILES_FORCE_POLLING=true
  exec uvicorn "$APP_MODULE" \
    --host "$HOST" \
    --port "$PORT" \
    --proxy-headers \
    --forwarded-allow-ips='*' \
    --reload \
    --reload-dir /usr/src/app \
    --reload-include '*.py' \
    --reload-exclude '.git/*' \
    --reload-exclude '__pycache__/*' \
    --reload-exclude '.venv/*' \
    --log-level "$LOG_LEVEL"
else
  echo "[entrypoint] Production mode with gunicorn..."
  # Note: APP_MODULE is module:var (your FastAPI instance variable)
  exec gunicorn "$APP_MODULE" \
    --workers "$WORKERS" \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind "$HOST:$PORT" \
    --access-logfile '-' \
    --log-level "$LOG_LEVEL"
fi