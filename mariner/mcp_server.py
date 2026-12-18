"""Separate MCP server. v0.1 tools are read-only and demo-oriented."""
from mcp.server.fastmcp import FastMCP
from .services.data import load_demo
from .services.risk import build_assessment
from .services.scanners import get_scanner_status as scanner_status_data
mcp = FastMCP("Project Mariner")
@mcp.tool()
def get_insured_profile() -> dict:
    """Get the synthetic insured profile used by the Mariner demo."""
    return load_demo()["insured"]
@mcp.tool()
def get_asset_inventory() -> list:
    """Get synthetic asset inventory; no live OT discovery is performed."""
    return load_demo()["assets"]
@mcp.tool()
def get_vulnerability_findings() -> list:
    """Get synthetic scanner findings, not live scan results."""
    return load_demo()["findings"]
@mcp.tool()
def get_threat_advisories_and_takedowns() -> list:
    """Get synthetic public-threat and takedown examples."""
    return load_demo()["threat_events"]
@mcp.tool()
def get_scanner_status() -> dict:
    """Return scanner adapter configuration status."""
    return scanner_status_data()
@mcp.tool()
def generate_underwriting_assessment() -> dict:
    """Generate an explainable demo assessment, not a binding underwriting decision."""
    return build_assessment()
if __name__ == "__main__": mcp.run()


from .services.onboarding import onboard_demo_data
from .services.tracing import get_traces, tracing_status

@mcp.tool()
def onboard_synthetic_test_data() -> dict:
    """Validate and onboard the bundled fictional power-sector test dataset."""
    return onboard_demo_data()

@mcp.tool()
def get_pipeline_traces() -> list:
    """Return recent local pipeline trace events."""
    return get_traces()

@mcp.tool()
def get_tracing_configuration() -> dict:
    """Return local and optional LangSmith tracing configuration status."""
    return tracing_status()
