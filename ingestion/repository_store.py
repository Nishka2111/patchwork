"""Manifest and file metadata persistence for indexed repositories."""
import json, re
from pathlib import Path
from config.settings import settings

def repository_root(repository_id: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}",repository_id): raise ValueError("Invalid repository identifier")
    return Path(settings.repository_path).resolve()/repository_id

def save_manifest(repository_id: str, manifest: dict) -> None:
    root=repository_root(repository_id); root.mkdir(parents=True,exist_ok=True)
    (root/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")

def load_manifest(repository_id: str) -> dict:
    return json.loads((repository_root(repository_id)/"manifest.json").read_text(encoding="utf-8"))

def list_repositories() -> list[dict]:
    base=Path(settings.repository_path)
    if not base.exists(): return []
    out=[]
    for manifest in base.glob("*/manifest.json"):
        try: out.append(json.loads(manifest.read_text(encoding="utf-8")))
        except Exception: continue
    return sorted(out,key=lambda x:x.get("created_at",""),reverse=True)
