"""Read-only repository investigation tools exposed to the model."""
import ast, json, re
from pathlib import Path
from langchain_core.tools import tool
from guardrails.repository_safety import resolve_repo_file
from retrieval.retriever import search
from guardrails.secrets import redact_secrets

DEPENDENCY_FILES={"requirements.txt","pyproject.toml","pipfile","package.json","pom.xml","cargo.toml","go.mod"}

def build_tools(root: str, repository_id: str, files: list[dict], top_k: int=8):
    base=Path(root).resolve()
    @tool
    def search_code(query: str, language: str="", file_filter: str="", top_k: int=8) -> str:
        """Search repository code using semantic and keyword retrieval. Optional language and path filters."""
        hits=search(repository_id,query,files,min(max(top_k,1),15),file_filter,language)
        return json.dumps(hits,ensure_ascii=False)
    @tool
    def search_file(pattern: str, query: str="") -> str:
        """Search one or more repository files by path pattern and optional content query."""
        matches=[]
        for f in files:
            if pattern.lower() not in f["path"].lower(): continue
            try: text=redact_secrets(resolve_repo_file(str(base),f["path"]).read_text(encoding="utf-8"))
            except Exception: continue
            lines=text.splitlines()
            for i,line in enumerate(lines,1):
                if not query or query.lower() in line.lower(): matches.append({"file_path":f["path"],"line":i,"text":line[:500]})
                if len(matches)>=100: break
            if len(matches)>=100: break
        return json.dumps(matches)
    @tool
    def get_file(path: str, start_line: int=1, end_line: int=200) -> str:
        """Read a repository file with line numbers and optional line range. Never executes it."""
        try: target=resolve_repo_file(str(base),path); lines=redact_secrets(target.read_text(encoding="utf-8")).splitlines()
        except Exception as exc: return json.dumps({"error":str(exc)})
        a=max(1,start_line); b=min(len(lines),max(a,end_line),a+399)
        return json.dumps({"file_path":path,"start_line":a,"end_line":b,"lines":[f"{i}: {lines[i-1]}" for i in range(a,b+1)]},ensure_ascii=False)
    @tool
    def find_references(symbol: str) -> str:
        """Find textual identifier occurrences across indexed files with file and line locations."""
        if not re.fullmatch(r"[A-Za-z_$][\w$]*",symbol): return "Invalid identifier."
        pattern=re.compile(r"\b"+re.escape(symbol)+r"\b"); found=[]
        for f in files:
            try: lines=redact_secrets(resolve_repo_file(str(base),f["path"]).read_text(encoding="utf-8")).splitlines()
            except Exception: continue
            for i,line in enumerate(lines,1):
                if pattern.search(line): found.append({"file_path":f["path"],"line":i,"text":line[:400]})
                if len(found)>=200: return json.dumps(found)
        return json.dumps(found)
    @tool
    def list_files(path_filter: str="", extension: str="", filename: str="") -> str:
        """List indexed files, optionally filtered by directory, extension or filename."""
        out=[f for f in files if path_filter.lower() in f["path"].lower() and (not extension or f["path"].lower().endswith(extension.lower())) and filename.lower() in f["name"].lower()]
        return json.dumps(out[:300])
    @tool
    def analyze_python(path: str) -> str:
        """Analyze a Python file with AST: imports, definitions, signatures, calls, docstrings, and lines."""
        try: source=redact_secrets(resolve_repo_file(str(base),path).read_text(encoding="utf-8")); tree=ast.parse(source)
        except Exception as exc: return json.dumps({"error":str(exc)})
        out={"imports":[],"definitions":[]}
        for node in ast.walk(tree):
            if isinstance(node,ast.Import): out["imports"] += [{"module":x.name,"line":node.lineno} for x in node.names]
            elif isinstance(node,ast.ImportFrom): out["imports"].append({"module":node.module,"line":node.lineno})
            elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                out["definitions"].append({"kind":"class" if isinstance(node,ast.ClassDef) else "function","name":node.name,"line":node.lineno,"end_line":getattr(node,"end_lineno",node.lineno),"signature":ast.unparse(node.args) if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) else "","docstring":ast.get_docstring(node),"calls":[n.func.id if isinstance(n.func,ast.Name) else n.func.attr if isinstance(n.func,ast.Attribute) else "call" for n in ast.walk(node) if isinstance(n,ast.Call)][:80]})
        return json.dumps(out,ensure_ascii=False)
    @tool
    def analyze_dependencies() -> str:
        """Inspect dependency manifest files; returns declared dependencies without vulnerability claims."""
        out=[]
        for f in files:
            if f["name"].lower() not in DEPENDENCY_FILES: continue
            try: data=redact_secrets(resolve_repo_file(str(base),f["path"]).read_text(encoding="utf-8"))[:20000]
            except Exception: continue
            out.append({"file_path":f["path"],"content":data})
        return json.dumps(out,ensure_ascii=False)
    @tool
    def retrieve_context(query: str, top_k: int=8, path_filter: str="") -> str:
        """Retrieve evidence chunks and nearby source context for an investigation question."""
        hits=search(repository_id,query,files,min(max(top_k,1),15),path_filter)
        # Context expansion uses source neighbors around the retrieved chunk.
        for hit in hits:
            try:
                lines=redact_secrets(resolve_repo_file(str(base),hit["metadata"]["file_path"]).read_text(encoding="utf-8")).splitlines()
                a=max(1,int(hit["metadata"]["start_line"])-4); b=min(len(lines),int(hit["metadata"]["end_line"])+4)
                hit["context"]={"start_line":a,"end_line":b,"text":"\n".join(f"{i}: {lines[i-1]}" for i in range(a,b+1))}
            except Exception: pass
        return json.dumps(hits,ensure_ascii=False)
    @tool
    def trace_execution(symbol: str) -> str:
        """Trace a plausible read-only path from symbol definitions to textual callers; references are not compiler-verified."""
        refs=json.loads(find_references.invoke({"symbol":symbol})); defs=[]
        for f in files:
            if f["path"].endswith(".py"):
                try: result=json.loads(analyze_python.invoke({"path":f["path"]}))
                except Exception: continue
                defs.extend({**d,"file_path":f["path"]} for d in result.get("definitions",[]) if d["name"]==symbol)
        return json.dumps({"definitions":defs,"textual_references":refs,"note":"Textual references are verified occurrences; call relationships are inferred from names and are not compiler-verified."})
    @tool
    def analyze_structure() -> str:
        """Summarize repository directories, languages, dependency manifests and likely entry points."""
        dirs=sorted({str(Path(f["path"]).parent) for f in files if str(Path(f["path"]).parent)!="."})
        entry=[f["path"] for f in files if f["name"].lower() in {"main.py","app.py","server.py","index.js","index.ts","main.go","main.rs","application.java"}]
        deps=[f["path"] for f in files if f["name"].lower() in DEPENDENCY_FILES]
        return json.dumps({"directories":dirs[:100],"file_count":len(files),"languages":sorted({f["language"] for f in files}),"entry_points":entry,"dependency_files":deps})
    return [search_code,search_file,get_file,find_references,list_files,analyze_python,analyze_dependencies,retrieve_context,trace_execution,analyze_structure]
