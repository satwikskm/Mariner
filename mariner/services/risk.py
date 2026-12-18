from .data import load_demo
def build_assessment():
    from .tracing import record_trace
    data = load_demo()
    return {
      "assessment_id":"MAR-POC-0001","insured":data["insured"],"findings":data["findings"],
      "threat_correlations":[{"event_id":e["event_id"],"event":e["title"],"source":e["source"],
        "confidence":e["confidence"],"relevance":e["relevance"],"matched_assets":[],
        "status":"Context only — no confirmed compromise or exposure"} for e in data["threat_events"]],
      "evidence_gaps":["Current incident-response exercise evidence not supplied.",
        "Backup restoration test evidence not supplied.","Exact gateway product/version applicability requires confirmation."],
      "underwriter_questions":["Confirm exact industrial gateway model, firmware version and vendor applicability.",
        "Provide evidence of remediation or compensating controls for the gateway concern.",
        "Provide a current backup restoration test report and recovery-time evidence.",
        "Confirm remote-access MFA coverage, including vendor and privileged accounts.",
        "Clarify segmentation between corporate IT and operational environments."],
      "decision_support":"Refer for evidence clarification and specialist review; no automated accept/decline decision.",
      "risk_label":"Elevated review attention","score":None,
      "score_note":"No actuarial or validated probability-of-loss score is calculated in this POC."
    }
