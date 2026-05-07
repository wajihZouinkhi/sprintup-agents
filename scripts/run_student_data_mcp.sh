#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec poetry run python -m src.mcp_servers.student_data_server
