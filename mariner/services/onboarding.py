import json, hashlib
from datetime import datetime, timezone
from pathlib import Path
from .data import DATA_PATH, load_demo
from .tracing import record_trace

def onboard_demo_data(reset: bool = False) -> dict:
    """Idempotently validate and load synthetic demo dataset into onboarding manifest."""
    data = load_demo()
    checks = {
        "insured_present": bool(data.get("insured", {}).get("id")),
        "assets_present": len(data.get("assets", [])) > 0,
        "documents_present": len(data.get("documents", [])) > 0,
        "findings_present": len(data.get("findings", [])) > 0,
        "threat_events_present": len(data.get("threat_events", [])) > 0,
        "all_assets_have_ids": all(a.get("asset_id") for a in data.get("assets", []))
    }
    passed = all(checks.values())
    raw = DATA_PATH.read_bytes()
    manifest = {
        "onboarding_id": "ONB-MARINER-DEMO-001",
        "dataset": "SunPeak Renewables synthetic test pack",
        "sha256": hashlib.sha256(raw).hexdigest(),
        "loaded_at": datetime.now(timezone.utc).isoformat(),
        "mode": "synthetic_demo",
        "checks": checks,
        "status": "completed" if passed else "needs_attention",
        "counts": {
            "assets": len(data.get("assets", [])),
            "documents": len(data.get("documents", [])),
            "findings": len(data.get("findings", [])),
            "threat_events": len(data.get("threat_events", []))
        },
        "reset_requested": reset,
        "limitations": ["Synthetic records only", "No production customer data loaded", "No live scan performed"]
    }
    manifest_path = Path(__file__).resolve().parents[1] / "data" / "onboarding_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    record_trace("onboard_synthetic_dataset", "chain", manifest["status"],
                 {"dataset": manifest["dataset"]}, {"counts": manifest["counts"], "checks": checks})
    return manifest
