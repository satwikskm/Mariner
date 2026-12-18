from pathlib import Path
import importlib
from mariner.services import evidence

def test_text_ingestion_and_cited_retrieval(tmp_path, monkeypatch):
    monkeypatch.setattr(evidence, "STORE", tmp_path)
    monkeypatch.setattr(evidence, "DB", tmp_path / "test.sqlite3")
    text = b"Vendor remote access uses shared accounts. Multi factor authentication was not evidenced for two shared vendor accounts. Backup restore testing evidence was not supplied."
    result = evidence.ingest_document("audit.txt", text, "text/plain")
    assert result["status"] == "extracted"
    assert result["chunk_count"] >= 1
    hits = evidence.retrieve_evidence("shared vendor accounts multi factor authentication", limit=5)
    assert hits
    assert hits[0]["filename"] == "audit.txt"
    assert hits[0]["page"] == 1
    assert "audit.txt (p. 1)" == hits[0]["citation"]

def test_sha256_is_stable(tmp_path):
    f=tmp_path/"x.txt"; f.write_text("mariner test")
    digest=evidence.sha256_file(str(f))
    assert len(digest)==64
    assert digest==evidence.sha256_file(str(f))
