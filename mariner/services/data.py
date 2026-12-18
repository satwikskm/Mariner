import json
from pathlib import Path
DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "demo.json"
def load_demo():
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)
