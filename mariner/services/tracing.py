import os
from datetime import datetime, timezone
from typing import Any
from .observability import configure_langsmith

_TRACE_EVENTS: list[dict[str, Any]] = []

def record_trace(name: str, run_type: str, status: str, inputs: dict | None = None,
                 outputs: dict | None = None, error: str | None = None):
    cfg = configure_langsmith()
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "name": name, "run_type": run_type, "status": status,
        "inputs": inputs or {}, "outputs": outputs or {}, "error": error,
        "tracing_backend": "LangSmith configured" if cfg["enabled"] else "Local only"
    }
    _TRACE_EVENTS.append(event)
    del _TRACE_EVENTS[:-200]
    return event

def get_traces():
    return list(reversed(_TRACE_EVENTS))

def tracing_status():
    cfg = configure_langsmith()
    return {
        "local_trace_viewer": True,
        "langsmith_enabled": cfg["enabled"],
        "project": cfg["project"],
        "endpoint_configured": bool(cfg["endpoint"]),
        "api_key_configured": cfg["api_key_configured"]
    }
