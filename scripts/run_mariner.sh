#!/usr/bin/env bash
# Project Mariner command runner.
# Every managed command is tagged with a run ID, timestamp, command label,
# start/end markers, and exit status in logs/command-execution.log.

set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

LOG_DIR="${MARINER_LOG_DIR:-$ROOT_DIR/logs}"
mkdir -p "$LOG_DIR"
RUN_ID="${MARINER_RUN_ID:-$(date '+%Y%m%d-%H%M%S')-$$}"
EXEC_LOG="$LOG_DIR/command-execution.log"
API_LOG="$LOG_DIR/api.log"
UI_LOG="$LOG_DIR/ui.log"
API_PID="$LOG_DIR/api.pid"
UI_PID="$LOG_DIR/ui.pid"

timestamp() { date '+%Y-%m-%dT%H:%M:%S%z'; }

run() {
  local tag="$1"
  shift
  local start status
  start="$(timestamp)"
  {
    printf '\n[%s] [RUN=%s] [TAG=%s] [START] ' "$start" "$RUN_ID" "$tag"
    printf '%q ' "$@"
    printf '\n'
  } | tee -a "$EXEC_LOG"

  set +e
  "$@" 2>&1 | tee -a "$EXEC_LOG"
  status=${PIPESTATUS[0]}
  set -e

  printf '[%s] [RUN=%s] [TAG=%s] [END] exit_code=%s\n' \
    "$(timestamp)" "$RUN_ID" "$tag" "$status" | tee -a "$EXEC_LOG"
  return "$status"
}

usage() {
  cat <<'USAGE'
Project Mariner command runner

Usage:
  ./scripts/run_mariner.sh setup       Create .venv and install requirements
  ./scripts/run_mariner.sh up          Start API + Streamlit using Docker Compose
  ./scripts/run_mariner.sh down        Stop Docker Compose services
  ./scripts/run_mariner.sh dev         Start API + Streamlit locally in background
  ./scripts/run_mariner.sh stop-dev   Stop locally started API + Streamlit
  ./scripts/run_mariner.sh test        Run the test suite
  ./scripts/run_mariner.sh onboard     Trigger synthetic test-data onboarding
  ./scripts/run_mariner.sh status      Show API health and onboarding/tracing status
  ./scripts/run_mariner.sh logs       Tail command, API and UI logs
  ./scripts/run_mariner.sh help

Environment:
  MARINER_API_URL   API base URL (default http://localhost:8000)
  MARINER_LOG_DIR   Log directory (default ./logs)
  MARINER_RUN_ID    Override run identifier
USAGE
}

require_venv() {
  if [[ ! -x ".venv/bin/python" ]]; then
    echo "Virtual environment not found. Run: ./scripts/run_mariner.sh setup" >&2
    return 1
  fi
}

start_local() {
  require_venv
  if [[ -f "$API_PID" ]] && kill -0 "$(cat "$API_PID")" 2>/dev/null; then
    echo "API already running (PID $(cat "$API_PID"))."
  else
    run "dev.api.start" bash -c \
      'nohup .venv/bin/uvicorn mariner.api:app --host 127.0.0.1 --port 8000 >"$1" 2>&1 & echo $! >"$2"' \
      _ "$API_LOG" "$API_PID"
  fi

  if [[ -f "$UI_PID" ]] && kill -0 "$(cat "$UI_PID")" 2>/dev/null; then
    echo "Streamlit already running (PID $(cat "$UI_PID"))."
  else
    run "dev.ui.start" bash -c \
      'nohup .venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8501 >"$1" 2>&1 & echo $! >"$2"' \
      _ "$UI_LOG" "$UI_PID"
  fi
  echo "UI:  http://localhost:8501"
  echo "API: http://localhost:8000/docs"
}

stop_pid_file() {
  local tag="$1" pidfile="$2"
  if [[ -f "$pidfile" ]]; then
    local pid
    pid="$(cat "$pidfile")"
    if kill -0 "$pid" 2>/dev/null; then
      run "$tag" kill "$pid"
    else
      echo "[$tag] process $pid is not running."
    fi
    rm -f "$pidfile"
  else
    echo "[$tag] no PID file found."
  fi
}

API_URL="${MARINER_API_URL:-http://localhost:8000}"

case "${1:-help}" in
  setup)
    if [[ ! -d .venv ]]; then run "setup.venv" python3 -m venv .venv; fi
    run "setup.pip.install" .venv/bin/python -m pip install --upgrade pip
    run "setup.requirements.install" .venv/bin/python -m pip install -r requirements.txt
    ;;
  up)
    [[ -f .env ]] || cp .env.example .env
    run "docker.compose.up" docker compose up --build -d
    ;;
  down)
    run "docker.compose.down" docker compose down
    ;;
  dev)
    start_local
    ;;
  stop-dev)
    stop_pid_file "dev.ui.stop" "$UI_PID"
    stop_pid_file "dev.api.stop" "$API_PID"
    ;;
  test)
    require_venv
    run "tests.pytest" .venv/bin/python -m pytest -q
    ;;
  onboard)
    run "onboarding.demo" curl --fail --silent --show-error \
      -X POST "$API_URL/onboarding/demo" -H "Content-Type: application/json"
    ;;
  status)
    run "status.health" curl --fail --silent --show-error "$API_URL/health"
    run "status.onboarding" curl --fail --silent --show-error "$API_URL/onboarding/status"
    run "status.tracing" curl --fail --silent --show-error "$API_URL/tracing/status"
    ;;
  logs)
    touch "$EXEC_LOG" "$API_LOG" "$UI_LOG"
    tail -n 100 -f "$EXEC_LOG" "$API_LOG" "$UI_LOG"
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac
