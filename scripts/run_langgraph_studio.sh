#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x ".venv/bin/langgraph" ]]; then
  echo "LangGraph CLI not found. Run: .venv/bin/pip install 'langgraph-cli[inmem]'"
  exit 1
fi
exec .venv/bin/langgraph dev --host 127.0.0.1 --port 2024
