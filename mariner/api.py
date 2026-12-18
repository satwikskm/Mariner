from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import tempfile, shutil
from .services.data import load_demo
from .services.evidence import inspect_document, ingest_document, list_documents
from .services.risk import build_assessment
from .services.scanners import get_scanner_status, DemoScannerAdapter
app = FastAPI(title="Project Mariner API",version="0.1.0",description="Synthetic-data-first cyber evidence and underwriting POC.")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:8501"],allow_methods=["*"],allow_headers=["*"])
@app.get("/health")
def health(): return {"status":"ok","mode":"demo","version":"0.1.0"}
@app.get("/insured")
def insured(): return load_demo()["insured"]
@app.get("/assets")
def assets(): return load_demo()["assets"]
@app.get("/documents")
def documents(): return {"demo_documents":load_demo()["documents"],"uploaded_documents":list_documents()}
@app.get("/threat-intel")
def threat_intel(): return load_demo()["threat_events"]
@app.get("/scanner-status")
def scanner_status(): return get_scanner_status()
@app.post("/assessment/run")
def run_assessment(): return build_assessment()
@app.post("/scanner/demo/{scanner_name}")
def run_demo_scanner(scanner_name: str):
    if scanner_name not in {"openvas","zap","trivy"}: raise HTTPException(404,"Unknown scanner adapter")
    return DemoScannerAdapter(scanner_name).run("MAR-POC-0001","SYNTHETIC-LAB-ONLY").__dict__
@app.post("/evidence/inspect")
async def inspect_uploaded_document(file: UploadFile = File(...)):
    suffix = Path(file.filename or "upload.bin").suffix
    with tempfile.NamedTemporaryFile(delete=False,suffix=suffix) as tmp:
        shutil.copyfileobj(file.file,tmp); path=tmp.name
    try: return inspect_document(path)
    finally: Path(path).unlink(missing_ok=True)


from .services.tracing import get_traces, tracing_status, record_trace
from .services.onboarding import onboard_demo_data

@app.post("/onboarding/demo")
def onboard_demo():
    return onboard_demo_data()

@app.get("/onboarding/status")
def onboarding_status():
    from pathlib import Path
    import json
    p = Path(__file__).resolve().parent / "data" / "onboarding_manifest.json"
    return json.loads(p.read_text()) if p.exists() else {"status":"not_started"}

@app.get("/tracing/status")
def get_tracing_status():
    return tracing_status()

@app.get("/tracing/events")
def tracing_events():
    return get_traces()


@app.post("/documents/ingest")
async def ingest_uploaded_document(file: UploadFile = File(...)):
    try:
        content = await file.read()
        if len(content) > 50 * 1024 * 1024:
            raise HTTPException(413, "Maximum upload size is 50 MB")
        result = ingest_document(file.filename or "uploaded_file", content, file.content_type or "application/octet-stream")
        from .services.tracing import record_trace
        record_trace("document_ingested", "tool", "success", inputs={"filename": result["filename"]}, outputs={"document_id": result["document_id"], "chunks": result["chunk_count"]})
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422, f"Document ingestion failed: {exc}")

@app.post("/analysis/run")
def run_evidence_analysis():
    from .services.ai_analysis import run_evidence_analysis
    from .services.tracing import record_trace
    result = run_evidence_analysis()
    record_trace("evidence_ai_analysis", "chain", result["status"], outputs={"orchestrator": result["orchestrator"], "citations": len(result["citations"])})
    return result


from pydantic import BaseModel

class ChatRequest(BaseModel):
    question: str
    history: list[dict] = []

@app.post("/analysis/chat")
def analysis_chat(request: ChatRequest):
    from .services.evidence import retrieve_evidence
    from .services.observability import configure_langsmith
    from .services.tracing import record_trace
    from datetime import datetime
    import os
    configure_langsmith()
    question=request.question.strip()
    if not question:
        raise HTTPException(400, "Question cannot be empty")
    evidence=retrieve_evidence(question, limit=6)
    context="\\n\\n".join(f"[{x['citation']}]\\n{x['text']}" for x in evidence)
    history="\\n".join(f"{m.get('role','user')}: {m.get('content','')}" for m in request.history[-8:])
    prompt=f"""You are Mariner's cyber-insurance underwriting copilot. Answer using the supplied evidence only for insured-specific claims. Clearly distinguish evidence, applicant assertion, inference and unknown. Never invent facts or CVEs. If evidence is insufficient, say so. Do not make coverage accept/decline decisions. Cite document statements using [filename, p. N].
Conversation so far:
{history}
Question:
{question}
Retrieved evidence:
{context or 'No relevant uploaded evidence was retrieved.'}"""
    try:
        provider=os.getenv("MARINER_LLM_PROVIDER","ollama").lower()
        if provider=="openai":
            from langchain_openai import ChatOpenAI
            model=ChatOpenAI(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),api_key=os.getenv("OPENAI_API_KEY"),temperature=0)
        else:
            from langchain_ollama import ChatOllama
            model=ChatOllama(model=os.getenv("OLLAMA_MODEL","llama3.2:latest"),base_url=os.getenv("OLLAMA_BASE_URL","http://127.0.0.1:11434"),temperature=0)
        answer=model.invoke(prompt)
        record_trace("mariner_chat_turn","chain","success",inputs={"question":question},outputs={"citations":len(evidence)})
        return {"answer":str(answer.content),"citations":[{"document":x["filename"],"page":x["page"],"citation":x["citation"],"document_id":x["document_id"]} for x in evidence],"retrieved_chunks":len(evidence)}
    except Exception as exc:
        record_trace("mariner_chat_turn","chain","error",inputs={"question":question},error=str(exc))
        raise HTTPException(503, f"AI chat failed: {exc}")
