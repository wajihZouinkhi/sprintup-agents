#!/usr/bin/env bash
# Run the curriculum MCP server over stdio (for Claude Desktop / other MCP clients).
set -euo pipefail
cd "$(dirname "$0")/.."
exec poetry run python -m src.mcp_servers.curriculum_server
