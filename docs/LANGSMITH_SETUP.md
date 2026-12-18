# LangSmith setup

1. Create or select a LangSmith workspace/project.
2. Copy `.env.example` to `.env` if you do not already have a local `.env`.
3. Set `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY=<your own key>`, and `LANGSMITH_PROJECT=mariner-local-poc`.
4. Keep `.env` private. It is gitignored and intentionally excluded from the distributable ZIP.
5. Restart both API and Streamlit processes after changing `.env`.
6. Open Connectors → Send test trace to LangSmith. Then inspect the `mariner-local-poc` project in LangSmith.

The UI reports a successful local smoke-test invocation; independently confirm the remote run appears in LangSmith. The local trace buffer and remote LangSmith tracing are separate.
