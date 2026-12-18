from dataclasses import dataclass
from typing import Any
@dataclass
class ScanResult:
    scanner: str
    mode: str
    status: str
    findings: list[dict[str, Any]]
    note: str
class DemoScannerAdapter:
    def __init__(self, scanner_name: str): self.scanner_name = scanner_name
    def run(self, assessment_id: str, approved_scope_id: str) -> ScanResult:
        from .data import load_demo
        return ScanResult(self.scanner_name,"DEMO_FIXTURE","completed",load_demo()["findings"],
                          "Synthetic fixture only. No network scan was executed.")
def get_scanner_status():
    return {name:{"configured":False,"mode":"disabled","reason":"No authenticated authorized lab connector configured"}
            for name in ["openvas","zap","trivy"]}
