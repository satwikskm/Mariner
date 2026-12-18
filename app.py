import os, json, time, hashlib, requests, streamlit as st
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv
from mariner.services.data import load_demo
from mariner.services.risk import build_assessment
from mariner.services.evidence import inspect_document

load_dotenv()
API=os.getenv("MARINER_API_URL","http://127.0.0.1:8000").rstrip("/")
N8N_WEBHOOK=os.getenv("MARINER_DOCUMENT_WEBHOOK","http://127.0.0.1:5678/webhook/mariner-document-upload")
st.set_page_config(page_title="Mariner | Cyber Insurance Intelligence",page_icon="⚓",layout="wide",initial_sidebar_state="collapsed")
data=load_demo()
for k,v in {"plant_name":data["insured"]["name"],"capacity":"250 MW","location":"Rajasthan, India","utility":"Solar PV","uploaded_docs":[],"activity":[],"workflow_state":"Ready","last_assessment":None,"ai_result":None}.items():
    if k not in st.session_state: st.session_state[k]=v

st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp { background: #071522; color: #E8F1F7; }
.block-container { padding: 2.0rem 1.35rem 2rem; max-width: 1700px; }

/* Mariner brand/header */
[data-testid="stHeader"] { background: #071522; height: 3.5rem; z-index: 1000; }
[data-testid="stToolbar"] { right: 1rem; }
[data-testid="stAppViewContainer"] > .main { padding-top: 0; }
.topbrand { display:flex; align-items:center; justify-content:space-between; gap:16px;
  border-bottom:1px solid #294257; padding:4px 0 13px; margin-bottom:16px; }
.brand { font-size:1.35rem; font-weight:800; letter-spacing:.3px; color:#FFFFFF; }
.brand span { color:#22D3C5; }
.subtle { color:#B8C7D5; font-size:.86rem; }

/* Main horizontal navigation: Workspace, Plants, Evidence, Connectors,
   AI Analysis, Underwriting and Reports. This is st.radio, not the sidebar. */
div[data-testid="stRadio"] { margin: 0 0 1.15rem 0; }
div[data-testid="stRadio"] > div[role="radiogroup"] {
  display:flex; flex-wrap:wrap; align-items:center; gap:.55rem;
  padding:.55rem; background:#0D2031; border:1px solid #29465D;
  border-radius:14px; width:100%;
}
div[data-testid="stRadio"] [role="radiogroup"] label {
  display:flex; align-items:center; gap:.45rem; margin:0;
  padding:.58rem .95rem; border:1px solid #36536A; border-radius:9px;
  background:#142B40; color:#E8F1F7 !important; cursor:pointer;
  transition:background .15s ease, border-color .15s ease;
}
div[data-testid="stRadio"] [role="radiogroup"] label p,
div[data-testid="stRadio"] [role="radiogroup"] label span,
div[data-testid="stRadio"] [role="radiogroup"] label div[data-testid="stMarkdownContainer"] {
  color:#E8F1F7 !important; opacity:1 !important;
}
div[data-testid="stRadio"] [role="radiogroup"] label:hover {
  background:#243D55 !important; border-color:#22B8B0 !important;
}
div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {
  background:#087F8C !important; border-color:#31D6D0 !important;
  box-shadow:0 0 0 1px #31D6D033, 0 4px 14px #00000030;
}
div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) p,
div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) span {
  color:#FFFFFF !important; font-weight:700 !important;
}
div[data-testid="stRadio"] input { accent-color:#22D3C5; }

/* Sidebar fallback if it is opened in Streamlit */
[data-testid="stSidebar"] { background:#101B2D !important; }
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label { color:#F1F5F9 !important; opacity:1 !important; }


/* AI Analysis: readable model output and dark, consistent chat surfaces */
div[data-testid="stChatMessage"] {
  background: #102438 !important;
  border: 1px solid #29465D !important;
  border-radius: 14px !important;
  padding: 1rem 1.05rem !important;
  margin: .55rem 0 !important;
  color: #EAF2F8 !important;
}
div[data-testid="stChatMessage"] *,
div[data-testid="stChatMessage"] p,
div[data-testid="stChatMessage"] li,
div[data-testid="stChatMessage"] span,
div[data-testid="stChatMessage"] strong,
div[data-testid="stChatMessage"] em {
  color: #EAF2F8 !important;
  opacity: 1 !important;
}
div[data-testid="stChatMessage"] pre,
div[data-testid="stChatMessage"] code {
  background: #071522 !important;
  color: #EAF2F8 !important;
  border: 1px solid #29465D !important;
  border-radius: 7px !important;
}
div[data-testid="stChatInput"] {
  background: #0D2031 !important;
  border: 1px solid #36536A !important;
  border-radius: 13px !important;
  padding: .35rem !important;
}
div[data-testid="stChatInput"] textarea,
div[data-testid="stChatInput"] textarea:focus {
  background: #102438 !important;
  color: #F1F5F9 !important;
  -webkit-text-fill-color: #F1F5F9 !important;
  caret-color: #22D3C5 !important;
  border: 0 !important;
  box-shadow: none !important;
}
div[data-testid="stChatInput"] textarea::placeholder {
  color: #AFC0CE !important;
  -webkit-text-fill-color: #AFC0CE !important;
  opacity: 1 !important;
}
div[data-testid="stChatInput"] button {
  background: #0C9F98 !important;
  color: #041923 !important;
  border: 1px solid #22D3C5 !important;
}
.ai-response {
  background: #102438;
  color: #F1F5F9;
  border: 1px solid #29465D;
  border-radius: 13px;
  padding: 1.1rem 1.25rem;
  margin: .6rem 0 1rem;
}
.ai-response p, .ai-response li, .ai-response span,
.ai-response strong, .ai-response em, .ai-response h1,
.ai-response h2, .ai-response h3, .ai-response h4 {
  color: #F1F5F9 !important;
  opacity: 1 !important;
}
.ai-response a { color: #55DAD2 !important; }
.ai-response blockquote {
  border-left: 3px solid #22D3C5;
  background: #0B1D2D;
  padding: .55rem .85rem;
  color: #DCE8F0 !important;
}


/* Streamlit chat dock: remove the white floating surface around chat_input */
[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stChatInput"],
[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] form,
.stChatFloatingInputContainer,
.stChatFloatingInputContainer > div {
  background: #071522 !important;
  background-color: #071522 !important;
  color: #EAF2F8 !important;
  box-shadow: none !important;
}
[data-testid="stBottom"] {
  border-top: 1px solid #29465D !important;
}
[data-testid="stChatInput"] textarea,
[data-testid="stChatInput"] textarea:focus,
[data-testid="stChatInput"] input {
  background: #102438 !important;
  color: #F1F5F9 !important;
  -webkit-text-fill-color: #F1F5F9 !important;
  caret-color: #22D3C5 !important;
}
[data-testid="stChatInput"] [data-baseweb="textarea"],
[data-testid="stChatInput"] [data-baseweb="input"],
[data-testid="stChatInput"] [data-baseweb="base-input"] {
  background: #102438 !important;
  border-color: #36536A !important;
  box-shadow: none !important;
}
[data-testid="stChatInput"] button,
[data-testid="stChatInput"] button svg {
  color: #041923 !important;
  fill: #041923 !important;
}

/* Expander header used by the Live activity feed */
[data-testid="stExpander"] {
  background: #0D2031 !important;
  border: 1px solid #29465D !important;
  border-radius: 13px !important;
  overflow: hidden !important;
}
[data-testid="stExpander"] details,
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary:hover,
[data-testid="stExpander"] [data-testid="stExpanderToggleIcon"] {
  background: #102438 !important;
  color: #EAF2F8 !important;
}
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary svg {
  color: #EAF2F8 !important;
  fill: #EAF2F8 !important;
}
[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
  background: #0D2031 !important;
  color: #EAF2F8 !important;
}
[data-testid="stExpander"] [data-testid="stMarkdownContainer"],
[data-testid="stExpander"] [data-testid="stMarkdownContainer"] p,
[data-testid="stExpander"] [data-testid="stMarkdownContainer"] span {
  color: #DCE8F0 !important;
}

/* Dashboard components */
div[data-testid="stMetric"] { background:#102438; border:1px solid #25445C; border-radius:12px; padding:12px; }
div[data-testid="stMetricLabel"] { color:#B8C7D5; }
div[data-testid="stMetricValue"] { color:#F2F8FC; }
div.stButton > button { border-radius:9px; border:1px solid #167F83; background:#0C9F98; color:#031A24; font-weight:700; }
div.stButton > button:hover { background:#22D3C5; color:#031A24; border-color:#22D3C5; }
div[data-testid="stFileUploader"] { background:#0D2133; border:1px dashed #18B9B0; border-radius:13px; padding:12px; }
section[data-testid="stFileUploaderDropzone"] { background:#0D2133; }
div[data-testid="stDataFrame"] { border:1px solid #244158; border-radius:10px; }
hr { border-color:#244158; }
.panel { background:linear-gradient(145deg,#10263A,#0B1D2D); border:1px solid #25445C; border-radius:13px; padding:15px 17px; margin-bottom:12px; }
.panel-title { font-size:1.04rem; font-weight:750; color:#F1F5F9; margin-bottom:8px; }
.statusok { color:#31D6A2; font-weight:700; }
.statusbad { color:#FF737E; font-weight:700; }
.statuswait { color:#F3C35F; font-weight:700; }
.step { background:#102438; border:1px solid #28465C; border-radius:12px; padding:12px; text-align:center; min-height:83px; }
.stepactive { border:1px solid #16C8BC; box-shadow:0 0 12px #12B8AE33; }
.stepdone { border:1px solid #159B72; }
.riskbox { background:#102438; border:1px solid #25445C; border-radius:13px; padding:18px; }
.small { font-size:.78rem; color:#B8C7D5; }
@media (max-width:800px) {
  .block-container { padding:1.2rem .8rem 1.5rem; max-width:100%; }
  .topbrand { align-items:flex-start; flex-direction:column; gap:8px; padding:8px 0 14px; }
  .brand { font-size:1.15rem; }
  div[data-testid="stRadio"] [role="radiogroup"] label { padding:.5rem .7rem; }
}
</style>
""",unsafe_allow_html=True)

# top navigation as requested
st.markdown(
    '<div class="topbrand"><div><div class="brand">〰 MARINER <span>│</span> Cyber Insurance Intelligence</div><div class="subtle">Power-sector cyber risk underwriting workbench</div></div><div class="subtle">LOCAL DEMO ENVIRONMENT　•　UNDERWRITER</div></div>',unsafe_allow_html=True)
pages=["Workspace","Plants","Evidence","Connectors","AI Analysis","Underwriting","Reports"]
if "page" not in st.session_state: st.session_state.page="Workspace"
selected=st.radio("Main navigation",pages,index=pages.index(st.session_state.page),horizontal=True,label_visibility="collapsed")
st.session_state.page=selected

def api_get(path,timeout=5):
    try:
        r=requests.get(API+path,timeout=timeout); r.raise_for_status(); return r.json(),None
    except Exception as e:return None,str(e)
def api_post(path,**kwargs):
    r=requests.post(API+path,timeout=kwargs.pop("timeout",45),**kwargs); r.raise_for_status(); return r.json()
def add_activity(title,detail,status="Completed"):
    st.session_state.activity.insert(0,{"time":datetime.now().strftime("%H:%M:%S"),"title":title,"detail":detail,"status":status})
    st.session_state.activity=st.session_state.activity[:30]
def pill(text,kind="ok"):
    cls={"ok":"statusok","bad":"statusbad","wait":"statuswait"}.get(kind,"")
    st.markdown(f'<span class="{cls}">● {text}</span>',unsafe_allow_html=True)
def workflow():
    labels=[("1","Plant Onboarding"),("2","Document Submission"),("3","Document Processing"),("4","Risk Assessment"),("5","Review & Decision")]
    active={"Workspace":1,"Plants":1,"Evidence":2,"Connectors":2,"AI Analysis":3,"Underwriting":4,"Reports":5}.get(selected,1)
    cols=st.columns(5)
    for i,(n,label) in enumerate(labels,1):
        cls="stepactive" if i==active else ("stepdone" if i<active else "step")
        cols[i-1].markdown(f'<div class="step {cls}"><b>{n}</b><br><b>{label}</b><div class="small">{"Current stage" if i==active else ("Complete" if i<active else "Pending")}</div></div>',unsafe_allow_html=True)
    st.write("")
def connector_status(url,path=""):
    try:
        r=requests.get(url.rstrip("/") + path,timeout=3); return r.ok, str(r.status_code)
    except Exception as e:return False,str(e)[:100]


def render_assessment_summary(report):
    if not isinstance(report,dict) or not report:
        st.info("No assessment generated yet.")
        return
    metrics=st.columns(4)
    metrics[0].metric("Risk indicator",report.get("risk_score","—"))
    metrics[1].metric("Risk attention",report.get("risk_label","Review required"))
    metrics[2].metric("Findings",len(report.get("findings",[]) or []))
    metrics[3].metric("Evidence gaps",len(report.get("evidence_gaps",[]) or []))
    if report.get("decision_support"):
        st.markdown("**Underwriter summary**")
        st.write(report["decision_support"])
    findings=report.get("findings",[]) or []
    if findings:
        st.markdown("**Security findings**")
        rows=[]
        for f in findings:
            rows.append({
                "Finding":f.get("finding_id",f.get("id","—")),
                "Title":f.get("title","—"),
                "Severity":f.get("severity","—"),
                "Asset":f.get("asset_id","—"),
                "CVE":f.get("cve","—"),
                "Status":f.get("status","—"),
                "Source":f.get("source","—")
            })
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        for i,f in enumerate(findings):
            title=f.get("title",f"Finding {i+1}")
            with st.expander(f"{f.get('finding_id','Finding')} · {title}"):
                st.write(f.get("description") or f.get("evidence") or "No additional description supplied.")
                st.caption("Evidence/source: "+str(f.get("source","Not specified")))
    gaps=report.get("evidence_gaps",[]) or []
    if gaps:
        st.markdown("**Evidence gaps requiring follow-up**")
        for gap in gaps: st.markdown(f"- {gap}")
    # Raw structure is deliberately available only as an optional diagnostic view.
    with st.expander("Technical details · raw JSON"):
        st.json(report)

# persistent context card
left,right=st.columns([3,1])
with left:
    st.markdown(f"### {selected}")
    st.caption("Mariner / "+selected)
with right:
    ok,detail=connector_status(API,"/health")
    pill("API connected" if ok else "API unavailable","ok" if ok else "bad")
workflow()

if selected in ["Workspace","Plants"]:
    st.markdown('<div class="panel"><div class="panel-title">Plant onboarding</div><div class="subtle">Register the insured plant and establish the asset perimeter before document submission and cyber assessment.</div></div>',unsafe_allow_html=True)
    c1,c2,c3,c4=st.columns(4)
    with c1: st.metric("Plant",st.session_state.plant_name)
    with c2: st.metric("Capacity",st.session_state.capacity)
    with c3: st.metric("Location",st.session_state.location)
    with c4: st.metric("Technology",st.session_state.utility)
    with st.form("plant_onboard"):
        a,b=st.columns(2)
        with a:
            name=st.text_input("Plant / insured legal name",st.session_state.plant_name)
            capacity=st.text_input("Installed capacity",st.session_state.capacity)
        with b:
            location=st.text_input("Operating location",st.session_state.location)
            utility=st.selectbox("Plant technology",["Solar PV","Wind","Hydro","Thermal","Battery storage","Transmission & Distribution"],index=["Solar PV","Wind","Hydro","Thermal","Battery storage","Transmission & Distribution"].index(st.session_state.utility) if st.session_state.utility in ["Solar PV","Wind","Hydro","Thermal","Battery storage","Transmission & Distribution"] else 0)
        submitted=st.form_submit_button("Save plant details",type="primary")
    if submitted:
        st.session_state.plant_name=name;st.session_state.capacity=capacity;st.session_state.location=location;st.session_state.utility=utility
        add_activity("Plant details registered",f"{name} · {capacity} · {location}")
        st.success("Plant details saved in this session.")
    st.markdown("#### Onboarding automation")
    n8nok,n8ndetail=connector_status(os.getenv("N8N_BASE_URL","http://127.0.0.1:5678"),"/healthz")
    x,y=st.columns([2,1])
    with x:
        st.markdown('<div class="panel"><div class="panel-title">n8n · Onboarding workflow</div><div class="subtle">The existing demo onboarding automation remains separate and unchanged. Trigger it from this interface to populate the synthetic demo dataset.</div></div>',unsafe_allow_html=True)
    with y:
        pill("n8n reachable" if n8nok else "n8n unavailable","ok" if n8nok else "bad")
        if st.button("Run demo onboarding",use_container_width=True):
            try:
                result=api_post("/onboarding/demo")
                add_activity("Demo onboarding completed",str(result.get("status","Completed")))
                st.success("Demo onboarding workflow completed.")
                st.json(result)
            except Exception as e: st.error(f"Onboarding failed: {e}")
    st.info("Next: submit plant documents in the Evidence workspace. n8n is used as the document intake and processing orchestrator when the document webhook is configured.")

elif selected=="Evidence":
    st.markdown('<div class="panel"><div class="panel-title">Documents & evidence submission</div><div class="subtle">Upload plant engineering, insurance, financial and maintenance records. n8n receives each file and orchestrates evidence inspection.</div></div>',unsafe_allow_html=True)
    cats=st.columns(4)
    for c,(ico,title,desc) in zip(cats,[("📁","Engineering Reports","Design, EPC, as-built"),("🛡️","Insurance Documents","Policy, claims history"),("▥","Financial Statements","P&L, audited financials"),("🔧","Maintenance Records","O&M logs, inspections")]):
        c.markdown(f'<div class="panel"><div class="panel-title">{ico} {title}</div><div class="small">{desc}</div></div>',unsafe_allow_html=True)
    n8nbase=os.getenv("N8N_BASE_URL","http://127.0.0.1:5678")
    webhook=os.getenv("MARINER_DOCUMENT_WEBHOOK",N8N_WEBHOOK)
    with st.expander("Document automation connection",expanded=True):
        st.caption("n8n document webhook")
        st.code(webhook)
        st.caption("Set MARINER_DOCUMENT_WEBHOOK in .env to the active webhook URL. The separate document-upload workflow is provided in n8n/Mariner_Document_Upload.workflow.json.")
    uploads=st.file_uploader("Drag and drop plant documents or browse files",type=["pdf","docx","xlsx","csv","txt","md","png","jpg","jpeg"],accept_multiple_files=True)
    if uploads and st.button("Submit documents through n8n",type="primary"):
        if not webhook:
            st.error("Configure MARINER_DOCUMENT_WEBHOOK first.")
        else:
            bar=st.progress(0); status=st.empty()
            for i,f in enumerate(uploads):
                status.info(f"Sending {f.name} to n8n document intake…")
                try:
                    # n8n Webhook node receives multipart binary as form field 'file'
                    resp=requests.post(webhook,files={"file":(f.name,f.getvalue(),f.type or "application/octet-stream")},data={"plant_name":st.session_state.plant_name,"plant_capacity":st.session_state.capacity,"plant_location":st.session_state.location},timeout=180)
                    if not resp.ok:
                        detail=resp.text[:1200]
                        raise RuntimeError(f"n8n returned HTTP {resp.status_code}: {detail}")
                    try: result=resp.json()
                    except Exception: result={"response":resp.text[:2000]}
                    st.session_state.uploaded_docs.append({"name":f.name,"size":len(f.getvalue()),"status":result.get("status","Ingested"),"result":result})
                    add_activity("Document accepted by n8n",f.name)
                except Exception as e:
                    st.session_state.uploaded_docs.append({"name":f.name,"size":len(f.getvalue()),"status":"Submission failed","result":str(e)})
                    add_activity("Document submission failed",f"{f.name}: {e}","Failed")
                bar.progress((i+1)/len(uploads))
            status.success("Document submission attempts completed. Review individual results below.")
    docs=st.session_state.uploaded_docs
    st.markdown("#### Uploaded documents")
    if docs:
        st.dataframe(pd.DataFrame([{"Document":d["name"],"Size (KB)":round(d["size"]/1024,1),"Status":d["status"]} for d in docs]),use_container_width=True,hide_index=True)
        with st.expander("Inspect n8n responses"):
            for d in docs: st.markdown(f"**{d['name']}**"); st.json(d["result"])
    else: st.info("No documents submitted in this session yet.")
    st.markdown("#### Evidence ingestion stages")
    for title,desc in [("File upload & workflow trigger","n8n receives file and plant metadata"),("Integrity inspection","Mariner API computes file fingerprint and metadata"),("Document classification","Workflow classifies the evidence type"),("Evidence extraction","Extraction/OCR capability depends on file type and configured processor"),("Indexing for retrieval","RAG indexing is not yet enabled in this POC")]:
        st.write("◉ **"+title+"** — "+desc)

elif selected=="Connectors":
    st.markdown("#### Integration health & diagnostics")
    st.caption("Run real tests from this page. A package being installed is not treated as a successful connection.")
    from mariner.services.observability import configure_langsmith
    cfg=configure_langsmith()
    api_ok,api_detail=connector_status(API,"/health")
    n8n_base=os.getenv("N8N_BASE_URL","http://127.0.0.1:5678")
    n8n_ok,n8n_detail=connector_status(n8n_base,"/healthz")
    ollama_base=os.getenv("OLLAMA_BASE_URL","http://127.0.0.1:11434")
    ollama_ok,ollama_detail=connector_status(ollama_base,"/api/tags")
    cards=st.columns(3)
    for col,(name,ok,detail) in zip(cards,[("Mariner API",api_ok,api_detail),("n8n",n8n_ok,n8n_detail),("Ollama HTTP",ollama_ok,ollama_detail)]):
        with col:
            st.metric(name,"Reachable" if ok else "Unavailable",detail)
    st.markdown("### Ollama · local model runtime")
    st.caption(f"Endpoint: {ollama_base} · Model: {os.getenv('OLLAMA_MODEL','llama3.2:latest')}")
    if st.button("Test Ollama model",key="test_ollama"):
        try:
            tags=requests.get(ollama_base.rstrip("/")+"/api/tags",timeout=8).json()
            available=[m.get("name") for m in tags.get("models",[])]
            from langchain_ollama import ChatOllama
            model_name=os.getenv("OLLAMA_MODEL","llama3.2:latest")
            answer=ChatOllama(model=model_name,base_url=ollama_base,temperature=0).invoke("Reply with exactly MARINER_OLLAMA_OK")
            st.success(f"Model invocation succeeded: {str(answer.content)[:160]}")
            st.caption("Models reported by Ollama: "+(", ".join(available) if available else "No models listed"))
            add_activity("Ollama connector test","Model invocation succeeded")
        except Exception as e:
            st.error(f"Ollama test failed: {e}")
            add_activity("Ollama connector test",str(e),"Failed")

    st.markdown("### LangChain · runtime and adapter")
    try:
        import langchain
        lc_version=getattr(langchain,"__version__","installed")
        from langchain_ollama import ChatOllama
        adapter=True; adapter_detail="langchain-ollama imported"
    except Exception as e:
        lc_version="Missing";adapter=False;adapter_detail=str(e)
    c1,c2=st.columns(2)
    c1.metric("LangChain",lc_version)
    c2.metric("Ollama adapter","Available" if adapter else "Missing")
    if st.button("Run LangChain chain test",key="test_langchain"):
        try:
            from langchain_core.prompts import ChatPromptTemplate
            from langchain_core.output_parsers import StrOutputParser
            chain=ChatPromptTemplate.from_messages([("human","Reply with exactly: MARINER_LANGCHAIN_CHAIN_OK")]) | ChatOllama(model=os.getenv("OLLAMA_MODEL","llama3.2:latest"),base_url=ollama_base,temperature=0) | StrOutputParser()
            result=chain.invoke({})
            st.success("Real LangChain chain executed: "+str(result)[:180])
            add_activity("LangChain chain test",str(result)[:120])
        except Exception as e:
            st.error(f"LangChain test failed: {e}")
            add_activity("LangChain chain test",str(e),"Failed")

    st.markdown("### LangSmith · remote tracing")
    st.write("Tracing enabled:", "Yes" if cfg["enabled"] else "No")
    st.write("Project:",cfg["project"])
    st.write("Endpoint:",cfg["endpoint"])
    st.write("API key configured:", "Yes" if cfg["api_key_configured"] else "No")
    if not cfg["api_key_configured"]:
        st.warning("Add LANGSMITH_API_KEY to your local .env. Never paste it into chat or commit it.")
    if st.button("Send test trace to LangSmith",type="primary",key="test_langsmith"):
        try:
            if not cfg["api_key_configured"]:
                raise RuntimeError("LANGSMITH_API_KEY is not configured in .env")
            os.environ["LANGSMITH_TRACING"]="true"
            os.environ["LANGSMITH_API_KEY"]=os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY","")
            os.environ["LANGSMITH_PROJECT"]=cfg["project"]
            from langsmith import Client, traceable
            @traceable(name="mariner_connector_smoke_test",project_name=cfg["project"])
            def mariner_trace_smoke_test(message:str):
                return {"status":"trace emitted","message":message,"timestamp":datetime.now(timezone.utc).isoformat()}
            output=mariner_trace_smoke_test("Mariner UI connector test")
            client=Client(api_key=os.environ["LANGSMITH_API_KEY"],api_url=cfg["endpoint"])
            try: client.flush()
            except Exception: pass
            st.success("Trace function completed. Check LangSmith project: "+cfg["project"])
            st.code(str(output))
            st.caption("If the run does not appear, verify workspace permissions and the configured project in LangSmith.")
            add_activity("LangSmith trace test",cfg["project"])
        except Exception as e:
            st.error(f"LangSmith trace test failed: {e}")
            add_activity("LangSmith trace test",str(e),"Failed")

    st.markdown("### LangGraph · graph runtime")
    if st.button("Test LangGraph execution",key="test_langgraph"):
        try:
            from typing import TypedDict
            from langgraph.graph import StateGraph, END
            class SmokeState(TypedDict):
                message:str
            graph=StateGraph(SmokeState)
            graph.add_node("mariner_smoke",lambda state:{"message":state["message"]+" -> graph executed"})
            graph.set_entry_point("mariner_smoke");graph.add_edge("mariner_smoke",END)
            result=graph.compile().invoke({"message":"Mariner"})
            st.success(result["message"])
            add_activity("LangGraph test",result["message"])
        except Exception as e:
            st.error(f"LangGraph test failed: {e}")
            add_activity("LangGraph test",str(e),"Failed")
    studio_url=os.getenv("LANGGRAPH_STUDIO_URL","http://127.0.0.1:2024")
    st.markdown("### LangGraph Studio endpoint")
    st.caption("Studio requires a running LangGraph Agent Server; installing LangGraph alone does not start Studio.")
    st.code(studio_url)
    if st.button("Check Studio server",key="test_studio"):
        try:
            rr=requests.get(studio_url.rstrip("/")+"/ok",timeout=4);rr.raise_for_status()
            st.success("LangGraph server is responding: "+rr.text[:300])
        except Exception as e:
            st.error(f"Studio server is not reachable: {e}. Start the Agent Server separately to use Studio.")
    st.markdown("### Recent local execution events")
    try:
        trace_data,_=api_get("/tracing/events")
        if trace_data: st.dataframe(pd.DataFrame(trace_data),use_container_width=True,hide_index=True)
        else: st.info("No local trace events yet.")
    except Exception: st.info("Local trace viewer is unavailable.")

elif selected=="AI Analysis":
    st.markdown("#### AI analysis & reasoning")
    st.caption("Use the connected model to analyse submitted evidence. Configure and test integrations in Connectors.")
    report=st.session_state.last_assessment
    if report:
        st.markdown("### Risk overview")
        render_assessment_summary(report)
    if st.button("Run evidence analysis with citations",type="primary"):
        try:
            analysis=api_post("/analysis/run",timeout=240)
            st.session_state["evidence_analysis"]=analysis
            add_activity("Evidence reasoning completed",f"{analysis.get('evidence_chunks_retrieved',0)} chunks · {analysis.get('orchestrator')}")
        except Exception as e: st.error(f"Evidence analysis failed: {e}")
    analysis=st.session_state.get("evidence_analysis")
    if analysis:
        st.markdown("### Evidence-grounded analysis")
        st.caption(f"Orchestrator: {analysis.get('orchestrator')} · Retrieved chunks: {analysis.get('evidence_chunks_retrieved')}")
        with st.container(border=True):
            st.markdown(analysis.get("reasoning",""))
        if analysis.get("citations"):
            st.markdown("**Source citations**")
            st.dataframe(pd.DataFrame(analysis["citations"]),use_container_width=True,hide_index=True)
    st.divider()
    st.markdown("### Mariner AI Copilot")
    st.caption("Ask questions about the plant, findings and submitted documents. Answers are grounded in retrieved evidence where available.")
    if "chat_history" not in st.session_state: st.session_state.chat_history=[]
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("citations"):
                st.caption("Sources: "+" · ".join(c["citation"] for c in msg["citations"]))
    question=st.chat_input("Ask Mariner about this assessment or its evidence...")
    if question:
        st.session_state.chat_history.append({"role":"user","content":question})
        try:
            with st.spinner("Retrieving evidence and asking the configured model..."):
                response=api_post("/analysis/chat",json={"question":question,"history":st.session_state.chat_history[:-1]},timeout=180)
            st.session_state.chat_history.append({"role":"assistant","content":response["answer"],"citations":response.get("citations",[])})
            add_activity("AI Copilot answered",f"{response.get('retrieved_chunks',0)} evidence chunks retrieved")
        except Exception as e:
            st.session_state.chat_history.append({"role":"assistant","content":f"I couldn't complete that request: {e}"})
            add_activity("AI Copilot failed",str(e),"Failed")
        st.rerun()
    st.warning("AI output is decision support, not verified fact. Verify cited source passages; an underwriter retains the coverage decision.")

elif selected=="Underwriting":
    st.markdown("#### Underwriter review")
    report=st.session_state.last_assessment or build_assessment()
    st.info("Human underwriter review is required. This prototype does not accept or decline coverage automatically.")
    st.write("**Insured:**",st.session_state.plant_name)
    st.write("**Risk attention:**",report.get("risk_label","Review required"))
    st.write(report.get("decision_support","Review supplied evidence and unresolved gaps."))
    st.dataframe(pd.DataFrame(report.get("findings",[])),use_container_width=True,hide_index=True)
    reviewer=st.text_input("Underwriter")
    decision=st.selectbox("Disposition",["Pending","Request further information","Refer to cyber specialist","Proceed subject to conditions","Decline — underwriter decision"])
    rationale=st.text_area("Underwriter rationale")
    conditions=st.text_area("Conditions / risk improvements")
    if st.button("Save underwriter review"):
        st.session_state.review={"reviewer":reviewer,"decision":decision,"rationale":rationale,"conditions":conditions,"saved_at":datetime.now(timezone.utc).isoformat()}
        add_activity("Underwriter review saved",decision);st.success("Review saved in this UI session.")

elif selected=="Reports":
    report=st.session_state.last_assessment or build_assessment()
    st.markdown("#### Final underwriting dossier")
    dossier={"plant":{"name":st.session_state.plant_name,"capacity":st.session_state.capacity,"location":st.session_state.location,"technology":st.session_state.utility},"assessment":report,"documents":st.session_state.uploaded_docs,"underwriter_review":st.session_state.get("review"),"generated_at":datetime.now(timezone.utc).isoformat()}
    st.markdown("### Plant")
    st.write(f"**{dossier['plant']['name']}** · {dossier['plant']['capacity']} · {dossier['plant']['location']} · {dossier['plant']['technology']}")
    st.markdown("### Assessment")
    render_assessment_summary(report)
    st.markdown("### Submitted documents")
    if dossier["documents"]:
        st.dataframe(pd.DataFrame([{"Document":d.get("name"),"Size (KB)":round(d.get("size",0)/1024,1),"Status":d.get("status")} for d in dossier["documents"]]),use_container_width=True,hide_index=True)
    else: st.info("No documents submitted in this UI session.")
    if dossier["underwriter_review"]:
        st.markdown("### Underwriter review")
        for k,v in dossier["underwriter_review"].items(): st.write(f"**{k.replace('_',' ').title()}:** {v}")
    with st.expander("Technical details · raw dossier JSON"):
        st.json(dossier)
    st.download_button("Export underwriting dossier JSON",json.dumps(dossier,indent=2),file_name="mariner_underwriting_dossier.json",mime="application/json",type="primary")

st.divider()
with st.expander("Live activity feed",expanded=True):
    if st.session_state.activity:
        for a in st.session_state.activity[:12]:
            symbol="✓" if a["status"]=="Completed" else "!" 
            st.markdown(f"**{symbol} {a['title']}**　<span class='small'>{a['time']} · {a['status']}</span><br><span class='small'>{a['detail']}</span>",unsafe_allow_html=True)
    else: st.caption("Workflow activity will appear here as actions execute.")