"""Repository processing and metadata collection."""
from __future__ import annotations
from pathlib import Path
import hashlib, time
from ingestion.chunker import chunk_source
from ingestion.file_filter import classify_path
from guardrails.secrets import redact_secrets

def index_repository(root: str | Path, repository_id: str, max_file_size_bytes: int = 2*1024*1024) -> dict:
    root=Path(root).resolve(); started=time.perf_counter()
    chunks=[]; files=[]; excluded=0; bytes_total=0; languages=set(); hashes=set(); functions=classes=0
    for path in sorted(root.rglob("*")):
        if not path.is_file(): continue
        rel=path.relative_to(root).as_posix()
        ok,lang,_=classify_path(rel)
        try:
            size=path.stat().st_size
            if not ok or size>max_file_size_bytes: excluded+=1; continue
            raw=path.read_bytes()
            text=redact_secrets(raw.decode("utf-8"))
        except (OSError, UnicodeDecodeError): excluded+=1; continue
        content_hash=hashlib.sha256(raw).hexdigest()
        if content_hash in hashes: excluded+=1; continue
        hashes.add(content_hash); bytes_total+=size; languages.add(lang)
        fc=chunk_source(rel,lang,text)
        for item in fc:
            item["metadata"].update(repository_id=repository_id, file_size=size, file_content_hash=content_hash, line_count=len(text.splitlines()), file_type="dependency" if lang=="Dependency/config" else "source")
        chunks.extend(fc)
        if lang=="Python":
            functions+=sum(x["metadata"]["chunk_type"] in ("function","method") for x in fc)
            classes+=sum(x["metadata"]["chunk_type"]=="class" for x in fc)
        files.append({"path":rel,"name":path.name,"extension":path.suffix.lower(),"language":lang,"size":size,"hash":content_hash,"lines":len(text.splitlines()),"file_type":"dependency" if lang=="Dependency/config" else "source"})
    return {"repository_id":repository_id,"files":files,"chunks":chunks,"stats":{"files_discovered":sum(1 for p in root.rglob("*") if p.is_file()),"files_indexed":len(files),"files_excluded":excluded,"languages":sorted(languages),"python_functions":functions,"python_classes":classes,"chunks":len(chunks),"duration_seconds":round(time.perf_counter()-started,2),"size_bytes":bytes_total}}
