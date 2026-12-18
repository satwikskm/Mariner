# Mariner UI and integration notes

## Navigation
- Connectors: run live tests for API, n8n, Ollama, LangChain, LangSmith, LangGraph and the optional LangGraph Agent Server / Studio endpoint.
- AI Analysis: run evidence analysis and use the evidence-grounded Mariner AI Copilot. Connector configuration and tests are not duplicated here.
- Plant, assessment, findings and dossier data are rendered as readable cards/tables. Raw JSON is available only in expandable technical detail sections.

## LangSmith
Set `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, `LANGSMITH_ENDPOINT` and `LANGSMITH_PROJECT` in the local `.env`. Restart the API and Streamlit processes after changing environment values. The Connectors page sends a real traceable smoke-test run; verify it in the selected LangSmith project. A local trace event is not proof of a remote LangSmith trace.

## LangGraph Studio
Studio requires the LangGraph Agent Server, not just the Python package. The project includes `langgraph.json` and `mariner/graph.py`. Install the LangGraph CLI and run `langgraph dev --host 127.0.0.1 --port 2024` from the project root. The Connectors page checks `GET http://127.0.0.1:2024/ok`; an unavailable server is reported as not running, not as connected.

## n8n
The existing `Mariner_Test_Data_Onboarding.workflow.json` is preserved. The separate document workflow forwards the uploaded binary to `POST http://127.0.0.1:8000/documents/ingest`. Import and activate it in n8n. Production webhook calls require an active workflow.

## AI copilot
`POST /analysis/chat` retrieves matching evidence from the local SQLite FTS index and invokes the configured LangChain chat model. Citations are returned alongside the answer. Retrieval is lexical, not vector embedding search. Model output is decision support, not a coverage decision.

## Run
`./scripts/run_mariner.sh setup`, then `./scripts/run_mariner.sh dev`.
