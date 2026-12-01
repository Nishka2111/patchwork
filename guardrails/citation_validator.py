"""Validate source citations against indexed repository files and line ranges."""
import re
from pathlib import Path

CITATION_RE=re.compile(r"\[([^\]\n:]+(?:/[^\]\n:]*)?):(\d+)(?:-(\d+))?\]")

def validate_citations(text: str, root: str | Path) -> dict:
    base=Path(root).resolve(); results=[]
    for match in CITATION_RE.finditer(text):
        rel,start_s,end_s=match.groups(); start=int(start_s); end=int(end_s or start)
        target=(base/rel).resolve()
        valid=target.is_file() and (target==base or base in target.parents)
        line_count=0
        if valid:
            try: line_count=len(target.read_text(encoding="utf-8").splitlines())
            except (OSError,UnicodeDecodeError): valid=False
        valid=valid and 1<=start<=end<=line_count
        results.append({"citation":match.group(0),"file_path":rel,"start_line":start,"end_line":end,"valid":bool(valid)})
    return {"citations":results,"valid_count":sum(x["valid"] for x in results),"invalid_count":sum(not x["valid"] for x in results),"validity_rate":sum(x["valid"] for x in results)/len(results) if results else 1.0}
