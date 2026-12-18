import json, os
from typing import TypedDict, Any
from .evidence import retrieve_evidence
from .risk import build_assessment
from .observability import configure_langsmith

class AnalysisState(TypedDict, total=False):
    assessment: dict
    evidence: list
    reasoning: str
    citations: list
    status: str

def _retrieve_node(state: AnalysisState):
    assessment=state.get("assessment") or build_assessment()
    queries=[" ".join([f.get("title",""),f.get("description",""),f.get("control","")]) for f in assessment.get("findings",[])]
    queries += assessment.get("evidence_gaps",[])
    found=[]; seen=set()
    for q in queries:
        for item in retrieve_evidence(q,limit=4):
            key=(item["document_id"],item["page"],item["chunk"])
            if key not in seen: seen.add(key); found.append(item)
    return {"assessment":assessment,"evidence":found,"citations":[{"document":x["filename"],"page":x["page"],"citation":x["citation"],"document_id":x["document_id"]} for x in found]}

def _reason_node(state: AnalysisState):
    configure_langsmith()
    provider=os.getenv("MARINER_LLM_PROVIDER","ollama").lower()
    context="\n\n".join(f"[SOURCE {i+1}: {e['citation']}]\n{e['text']}" for i,e in enumerate(state.get("evidence",[])))
    prompt=f"""You are a cyber insurance underwriting evidence analyst. Produce concise structured decision support.
Rules: use only supplied evidence for claims about this insured; distinguish directly stated facts, applicant assertions, inference, contradiction, and unknown. Never claim a control is effective merely because a policy says it exists. Cite each evidence-based statement using [filename, p. N]. If evidence is absent say 'Not evidenced in submitted documents'. Do not invent CVEs, plant facts, test outcomes, or risk scores. No accept/decline decision.
Assessment context:
{json.dumps(state.get('assessment',{}),ensure_ascii=False)}
Retrieved document evidence:
{context or 'No matching uploaded evidence was retrieved.'}
Return sections: Executive summary; Evidence-supported observations; Potential contradictions; Evidence gaps; Underwriter questions; Limitations."""
    try:
        if provider=="openai":
            from langchain_openai import ChatOpenAI
            model=ChatOpenAI(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),api_key=os.getenv("OPENAI_API_KEY"),temperature=0)
        else:
            from langchain_ollama import ChatOllama
            model=ChatOllama(model=os.getenv("OLLAMA_MODEL","llama3.2:latest"),base_url=os.getenv("OLLAMA_BASE_URL","http://127.0.0.1:11434"),temperature=0)
        answer=model.invoke(prompt)
        return {"reasoning":str(answer.content),"status":"completed"}
    except Exception as e:
        return {"reasoning":"LLM analysis could not run: "+str(e),"status":"llm_unavailable"}

def run_evidence_analysis(assessment=None):
    state={"assessment":assessment or build_assessment()}
    # LangGraph is the orchestration layer; fail clearly if dependency missing.
    try:
        from langgraph.graph import StateGraph, END
        graph=StateGraph(AnalysisState)
        graph.add_node("retrieve_evidence",_retrieve_node)
        graph.add_node("reason_over_evidence",_reason_node)
        graph.set_entry_point("retrieve_evidence")
        graph.add_edge("retrieve_evidence","reason_over_evidence")
        graph.add_edge("reason_over_evidence",END)
        result=graph.compile().invoke(state)
        graph_mode="langgraph"
    except ImportError:
        # Explicitly identified fallback for local development, not presented as LangGraph execution.
        state=_retrieve_node(state); state.update(_reason_node(state)); result=state; graph_mode="sequential_fallback"
    return {"status":result.get("status","completed"),"orchestrator":graph_mode,
      "evidence_chunks_retrieved":len(result.get("evidence",[])),
      "reasoning":result.get("reasoning",""),"citations":result.get("citations",[]),
      "evidence":result.get("evidence",[]),"assessment":result.get("assessment")}
