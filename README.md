# Project Mariner POC v0.1
Cyber Evidence & Underwriting Intelligence for the Power Sector.

## Run locally
Python 3.11+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn mariner.api:app --reload --port 8000
```
In another terminal: `streamlit run app.py`
MCP server: `python -m mariner.mcp_server`

Or use Docker: `cp .env.example .env && docker compose up --build`.

UI: http://localhost:8501 | API docs: http://localhost:8000/docs

## Included
- Streamlit underwriter dashboard
- FastAPI backend
- Separate Python MCP server (read-only demo tools)
- Document SHA-256 and basic metadata inspection
- Synthetic power-sector insured, asset inventory, findings and threat/takedown events
- Explainable underwriting report and JSON export
- Scanner adapter contracts for OpenVAS, ZAP and Trivy

## Safety and limitations
This is a synthetic-data-first POC. Scanner results shown in demo mode are fixtures, not live scan results. No live power-sector or OT systems are scanned. Active assessment integrations must be limited to explicitly authorized lab targets with allowlists, operator approval, rate limits and audit logs. A hash does not prove issuer identity; signature-marker detection is not cryptographic signature validation. CVE or takedown relevance does not prove compromise. Scores and recommendations are not actuarially validated or binding underwriting decisions.

## One-command runner (tagged execution logs)

Use the shell runner for setup, starting/stopping services, tests, demo onboarding,
and health checks. Each managed command is recorded with a run ID, tag, timestamp,
start/end marker, and exit code in `logs/command-execution.log`.

```bash
chmod +x scripts/run_mariner.sh
./scripts/run_mariner.sh setup
./scripts/run_mariner.sh dev
./scripts/run_mariner.sh status
./scripts/run_mariner.sh onboard
./scripts/run_mariner.sh test
./scripts/run_mariner.sh stop-dev
```

For Docker instead of local background services:

```bash
./scripts/run_mariner.sh up
./scripts/run_mariner.sh status
./scripts/run_mariner.sh down
```

Use `./scripts/run_mariner.sh logs` to follow the command, API, and UI logs.
Set `MARINER_RUN_ID` to correlate a group of executions, or `MARINER_LOG_DIR`
to write logs elsewhere. The runner logs commands it launches; commands typed
manually outside this script are not automatically intercepted.

## Evidence extraction, retrieval and AI reasoning update

- Upload through the separate n8n workflow `n8n/Mariner_Document_Upload.workflow.json`; it forwards the file to `POST /documents/ingest`.
- The API persists uploads under `data/evidence_store`, computes SHA-256, extracts PDF/DOCX/XLSX/TXT/MD/CSV/JSON text, chunks it and indexes it in SQLite FTS5.
- `POST /analysis/run` runs a LangGraph retrieval → LangChain reasoning flow. Default provider is Ollama; OpenAI can be selected through `.env`.
- The UI exposes this as **AI Analysis → Run evidence analysis with citations**.
- Test cases are in `testcases/SunPeak_Solar_Demo_Upload_Pack/`.

After updating the project on your Mac:
```bash
source .venv/bin/activate
pip install -r requirements.txt
```
For scanned-image OCR on macOS, install Tesseract separately with `brew install tesseract`; Python dependencies alone do not install the system OCR binary.

See `docs/EVIDENCE_AI_PIPELINE.md` for scope and limitations.
