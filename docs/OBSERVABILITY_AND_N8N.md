# n8n + LangChain/LangSmith tracing

## What is included
- Streamlit **Pipeline Tracing** page: local trace viewer.
- FastAPI `/tracing/status` and `/tracing/events`.
- Trace events for dataset onboarding and underwriting assessment.
- Optional LangSmith configuration through environment variables.
- Importable n8n workflow at `n8n/Mariner_Test_Data_Onboarding.workflow.json`.

## n8n setup
1. Start Mariner API and n8n in the same Docker network, or change the workflow URL to the reachable API base URL.
2. In n8n, choose **Workflows → Import from File**.
3. Select `n8n/Mariner_Test_Data_Onboarding.workflow.json`.
4. Execute the workflow manually.
5. Inspect the execution details and returned onboarding summary.

The included workflow uses a manual trigger. It does not run automatically on a schedule and does not fetch untrusted external files.

## LangSmith setup
1. Create a LangSmith API key in your LangSmith account.
2. Add these to `.env`:
   `LANGCHAIN_TRACING_V2=true`
   `LANGCHAIN_API_KEY=...`
   `LANGCHAIN_PROJECT=mariner-poc`
3. Restart the API process.
4. Use the Pipeline Tracing page and inspect the LangSmith project.

The current POC records application-level events locally. LangSmith credentials alone do not magically trace every function; the next integration step is to wrap actual LangChain chains/runnables with tracing callbacks. Do not place secrets or full sensitive customer documents in trace payloads.

## LangChain integration pattern
When adding a real LangChain Runnable, use a callback/tracing configuration and pass only redacted metadata. Keep evidence source IDs and hashes, not raw customer documents, in traces.
