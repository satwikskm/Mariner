from mariner.services.onboarding import onboard_demo_data
from mariner.services.tracing import get_traces

def test_demo_onboarding_completes():
    result = onboard_demo_data()
    assert result["status"] == "completed"
    assert result["counts"]["assets"] >= 1
    assert result["sha256"]

def test_onboarding_creates_trace():
    onboard_demo_data()
    assert any(x["name"] == "onboard_synthetic_dataset" for x in get_traces())
