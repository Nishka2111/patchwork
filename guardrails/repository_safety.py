"""Read-only repository access helpers."""
from pathlib import Path

def resolve_repo_file(root: str, requested: str) -> Path:
    base=Path(root).resolve(); candidate=(base/requested).resolve()
    if candidate!=base and base not in candidate.parents:
        raise ValueError("Requested path is outside the repository.")
    if not candidate.is_file(): raise FileNotFoundError(requested)
    return candidate
