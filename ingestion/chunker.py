"""Code-aware chunking with Python AST structure and safe text fallbacks."""
from __future__ import annotations
import ast, hashlib, re

def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()

def _chunk(path: str, language: str, lines: list[str], start: int, end: int, kind: str, symbol: str = "", cls: str = "", fn: str = "") -> dict:
    content = "".join(lines[start-1:end]).rstrip()
    return {"text": content, "metadata": {"file_path": path, "file_name": path.rsplit("/",1)[-1], "language": language, "chunk_type": kind, "start_line": start, "end_line": end, "symbol_name": symbol, "class_name": cls, "function_name": fn, "content_hash": digest(content)}}

def _python_chunks(path: str, source: str) -> list[dict]:
    lines = source.splitlines(keepends=True)
    tree = ast.parse(source)
    spans = []
    def visit(body, parent=""):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = node.name
                kind = "class" if isinstance(node, ast.ClassDef) else ("method" if parent else "function")
                # Include decorators in the source span.
                start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
                end = getattr(node, "end_lineno", node.lineno)
                spans.append((start, end, kind, f"{parent}.{name}".strip("."), parent, name if kind != "class" else ""))
                if isinstance(node, ast.ClassDef): visit(node.body, name)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # Nested functions are separately indexed without losing parent identity.
                    visit(node.body, f"{parent}.{name}".strip("."))
    visit(tree.body)
    chunks = [_chunk(path, "Python", lines, a, b, kind, symbol, cls, fn) for a,b,kind,symbol,cls,fn in spans]
    covered = set()
    for a,b,*_ in spans: covered.update(range(a,b+1))
    # Module imports and top-level statements remain searchable.
    free = [i for i in range(1, len(lines)+1) if i not in covered]
    if free:
        groups=[]; group=[free[0]]
        for n in free[1:]:
            if n == group[-1]+1 and len(group)<80: group.append(n)
            else: groups.append(group); group=[n]
        groups.append(group)
        chunks.extend(_chunk(path,"Python",lines,g[0],g[-1],"module") for g in groups if any(lines[i-1].strip() for i in g))
    return chunks

def _text_chunks(path: str, language: str, source: str, max_lines: int = 80, overlap: int = 8) -> list[dict]:
    lines=source.splitlines(keepends=True)
    if not lines: return []
    boundaries=[]
    if language == "Markdown":
        boundaries=[i for i,line in enumerate(lines,1) if re.match(r"^#{1,6}\s",line)]
    elif language in {"JavaScript","TypeScript","Java","Go","Rust","C","C++"}:
        boundaries=[i for i,line in enumerate(lines,1) if re.match(r"\s*(?:export\s+)?(?:async\s+)?(?:function|class|interface|type|const\s+\w+\s*=\s*(?:async\s*)?\(|def\s+\w+|func\s+\w+|fn\s+\w+)",line)]
    elif language in {"JSON","YAML","TOML","Dependency/config"}:
        boundaries=[i for i,line in enumerate(lines,1) if re.match(r"^\s*(?:\[[^]]+\]|[\w.-]+\s*:)\s*$",line)]
    starts=sorted(set([1]+boundaries))
    spans=[]
    for idx,start in enumerate(starts):
        next_start=starts[idx+1]-1 if idx+1<len(starts) else len(lines)
        pos=start
        while pos<=next_start:
            end=min(pos+max_lines-1,next_start)
            spans.append((pos,end))
            if end==next_start: break
            pos=end-overlap+1
    result=[]
    for a,b in spans:
        head=next((lines[i-1].strip() for i in range(a,min(b,a+2)+1) if re.match(r"\s*(?:export\s+)?(?:async\s+)?(?:function|class|interface|type|const|func|fn)\b",lines[i-1])),"")
        result.append(_chunk(path,language,lines,a,b,"symbol" if head else "section",head))
    return result

def chunk_source(path: str, language: str, source: str) -> list[dict]:
    if language == "Python":
        try: return _python_chunks(path, source)
        except (SyntaxError, ValueError): pass
    return _text_chunks(path, language, source)
