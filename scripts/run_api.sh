#!/usr/bin/env bash
# Start the FastAPI server with auto-reload for local dev.
set -euo pipefail
cd "$(dirname "$0")/.."
exec poetry run uvicorn src.main:app --host "${API_HOST:-0.0.0.0}" --port "${API_PORT:-8000}" --reload
