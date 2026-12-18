import hashlib, json, re, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "data" / "evidence_store"
DB = STORE / "evidence.sqlite3"
STORE.mkdir(parents=True, exist_ok=True)

def _db():
    con=sqlite3.connect(DB)
    con.row_factory=sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS documents(
      id TEXT PRIMARY KEY, filename TEXT, path TEXT, sha256 TEXT, size_bytes INTEGER,
      mime_type TEXT, page_count INTEGER, extracted_at TEXT, status TEXT, metadata TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS chunks(
      id INTEGER PRIMARY KEY AUTOINCREMENT, document_id TEXT, filename TEXT,
      page_number INTEGER, chunk_index INTEGER, text TEXT,
      FOREIGN KEY(document_id) REFERENCES documents(id))""")
    con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(document_id UNINDEXED, filename UNINDEXED, page_number UNINDEXED, chunk_index UNINDEXED, text)")
    return con

def sha256_file(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def _extract(path):
    p=Path(path); ext=p.suffix.lower(); pages=[]
    if ext==".pdf":
        from pypdf import PdfReader
        reader=PdfReader(str(p))
        pages=[(i+1,(page.extract_text() or "")) for i,page in enumerate(reader.pages)]
        # OCR fallback for scanned/image-only PDF pages when local OCR dependencies exist.
        if any(not text.strip() for _, text in pages):
            try:
                import fitz
                import pytesseract
                from PIL import Image
                import io
                pdf=fitz.open(str(p))
                ocr_pages=[]
                for i, page in enumerate(pdf):
                    existing=pages[i][1] if i < len(pages) else ""
                    if existing.strip():
                        ocr_pages.append((i+1,existing))
                    else:
                        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
                        img=Image.open(io.BytesIO(pix.tobytes("png")))
                        ocr_pages.append((i+1,pytesseract.image_to_string(img)))
                pages=ocr_pages
            except Exception:
                # Preserve native PDF text where available; a completely scanned PDF
                # will be rejected below with an actionable OCR dependency message.
                pass
    elif ext==".docx":
        from docx import Document
        d=Document(str(p)); pages=[(1,"\n".join(x.text for x in d.paragraphs))]
        for ti,t in enumerate(d.tables,1):
            pages[0]=(1,pages[0][1]+"\n"+ "\n".join(" | ".join(c.text for c in row.cells) for row in t.rows))
    elif ext in {".txt",".md",".csv",".json"}:
        pages=[(1,p.read_text(encoding="utf-8",errors="ignore"))]
    elif ext==".xlsx":
        from openpyxl import load_workbook
        wb=load_workbook(p,data_only=True,read_only=True)
        for ws in wb.worksheets:
            lines=[f"Sheet: {ws.title}"]
            for row in ws.iter_rows(values_only=True):
                vals=[str(v) for v in row if v is not None]
                if vals: lines.append(" | ".join(vals))
            pages.append((len(pages)+1,"\n".join(lines)))
    elif ext in {".png",".jpg",".jpeg",".tif",".tiff"}:
        try:
            import pytesseract
            from PIL import Image
            pages=[(1,pytesseract.image_to_string(Image.open(p)))]
        except Exception as e:
            pages=[(1,"")]
            raise RuntimeError("Image OCR requires Pillow, pytesseract and the Tesseract binary. "+str(e))
    else:
        raise ValueError(f"Unsupported document type: {ext}")
    return pages

def _chunks(text, size=1100, overlap=160):
    clean=re.sub(r"[ \t]+"," ",text).strip()
    if not clean:return []
    out=[]; start=0
    while start<len(clean):
        end=min(len(clean),start+size)
        if end<len(clean):
            boundary=clean.rfind(" ",start,end)
            if boundary>start+size//2:end=boundary
        out.append(clean[start:end])
        if end>=len(clean):break
        start=max(0,end-overlap)
    return out

def ingest_document(filename, content, mime_type="application/octet-stream"):
    doc_id=str(uuid.uuid4())
    safe=Path(filename).name
    suffix=Path(safe).suffix.lower()
    dest=STORE/(doc_id+suffix)
    dest.write_bytes(content)
    digest=sha256_file(dest)
    try:
        pages=_extract(dest)
        if not any(t.strip() for _,t in pages):
            if suffix==".pdf":
                raise ValueError("No selectable text extracted. For scanned PDF OCR install: brew install tesseract; then pip install pymupdf pytesseract Pillow.")
            raise ValueError("No text extracted from this document.")
        con=_db()
        con.execute("INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?,?)",(doc_id,safe,str(dest),digest,len(content),mime_type,len(pages),datetime.now(timezone.utc).isoformat(),"extracted",json.dumps({"extension":suffix})))
        idx=0
        for page,text in pages:
            for chunk in _chunks(text):
                idx+=1
                con.execute("INSERT INTO chunks(document_id,filename,page_number,chunk_index,text) VALUES(?,?,?,?,?)",(doc_id,safe,page,idx,chunk))
                con.execute("INSERT INTO chunks_fts(document_id,filename,page_number,chunk_index,text) VALUES(?,?,?,?,?)",(doc_id,safe,str(page),str(idx),chunk))
        con.commit(); con.close()
        return {"document_id":doc_id,"filename":safe,"size_bytes":len(content),"sha256":digest,"page_count":len(pages),"chunk_count":idx,"status":"extracted","extraction_method":suffix.lstrip(".")}
    except Exception:
        dest.unlink(missing_ok=True)
        raise

def inspect_document(path):
    p=Path(path); result={"filename":p.name,"size_bytes":p.stat().st_size,"sha256":sha256_file(path),"checked_at_utc":datetime.now(timezone.utc).isoformat(),"pdf_signature_marker_present":False,"verification_status":"Integrity fingerprint created; issuer authenticity not established","limitations":["A hash proves file identity only from the time it was calculated.","A PDF signature marker is not cryptographic signature validation.","Issuer identity requires trusted certificate and independent issuer verification."]}
    if p.suffix.lower()==".pdf":
        try:
            from pypdf import PdfReader
            reader=PdfReader(path);result["pages"]=len(reader.pages);result["metadata"]={str(k):str(v) for k,v in (reader.metadata or {}).items()}
        except Exception as exc:result["pdf_parse_warning"]=str(exc)
        data=p.read_bytes();result["pdf_signature_marker_present"]=b"/ByteRange" in data and b"/Contents" in data
    return result

def list_documents():
    con=_db(); rows=con.execute("SELECT id,filename,size_bytes,sha256,page_count,extracted_at,status FROM documents ORDER BY extracted_at DESC").fetchall();con.close()
    return [dict(r) for r in rows]

def retrieve_evidence(query, limit=8):
    con=_db()
    try:
        terms=[x for x in re.findall(r"[A-Za-z0-9_]{3,}",query)]
        if not terms:return []
        match=" OR ".join('"'+t.replace('"','')+'"' for t in terms[:20])
        rows=con.execute("""SELECT document_id,filename,page_number,chunk_index,text,bm25(chunks_fts) rank
          FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY rank LIMIT ?""",(match,limit)).fetchall()
        return [{"document_id":r["document_id"],"filename":r["filename"],"page":int(r["page_number"]),"chunk":int(r["chunk_index"]),"text":r["text"],"citation":f"{r['filename']} (p. {r['page_number']})"} for r in rows]
    except sqlite3.OperationalError:
        return []
    finally:con.close()
