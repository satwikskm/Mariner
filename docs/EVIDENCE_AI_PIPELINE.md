# Evidence AI pipeline

1. `POST /documents/ingest` persists uploaded evidence under `data/evidence_store/`, computes SHA-256, extracts text from PDF/DOCX/XLSX/CSV/TXT/MD/JSON, splits into overlapping chunks and indexes chunks in local SQLite FTS5.
2. `POST /analysis/run` retrieves evidence chunks relevant to the existing assessment findings and invokes a LangGraph graph with retrieval and reasoning nodes.
3. The reasoning node calls LangChain ChatOllama by default. Set `MARINER_LLM_PROVIDER=openai` plus `OPENAI_API_KEY` and `OPENAI_MODEL` for OpenAI-compatible cloud model use.
4. Citations are returned as filename + page number and document ID. For text/office files, page is a logical page/sheet index; it is not a PDF page citation.
5. OCR for scanned PDF pages is not yet automatic. Images require Pillow, pytesseract and the Tesseract system binary. Install Tesseract separately on macOS: `brew install tesseract`.

Limitations: SQLite FTS5 is lexical retrieval, not embedding-based vector search. It is a local POC index. LLM outputs can be wrong; verify every cited passage. The assessment score is not actuarially validated and the system cannot accept/decline coverage.
