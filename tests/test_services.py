from mariner.services.evidence import sha256_file
from mariner.services.risk import build_assessment
from mariner.services.data import load_demo
import tempfile, pathlib
def test_demo_profile_is_fictional(): assert "Fictional" in load_demo()["insured"]["description"]
def test_assessment_has_questions_and_no_fake_score():
    report=build_assessment(); assert report["underwriter_questions"]; assert report["score"] is None
def test_sha256():
    with tempfile.NamedTemporaryFile(delete=False) as f: f.write(b"mariner-test"); path=f.name
    try: assert len(sha256_file(path))==64
    finally: pathlib.Path(path).unlink()
