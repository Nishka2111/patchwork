from retrieval.retriever import lexical_search
from evaluation.metrics import hit_rate, precision_at_k
import retrieval.retriever as retriever

def test_lexical_search_and_metadata():
    files=[{"path":"auth.py","language":"Python","content":"def create_token(user): return user","metadata":{"file_path":"auth.py","start_line":1,"end_line":1,"content_hash":"a"}},{"path":"db.py","language":"Python","content":"connect database postgres","metadata":{"file_path":"db.py","start_line":1,"end_line":1,"content_hash":"b"}}]
    result=lexical_search(files,"create token",2)
    assert result[0]["metadata"]["file_path"]=="auth.py"
    assert hit_rate(result,{"auth.py"},1)==1
    assert precision_at_k(result,{"auth.py"},2)==0.5

def test_hybrid_search_preserves_repo_and_filters(monkeypatch):
    calls=[]
    def fake_query(repo,query,top_k,where):
        calls.append((repo,where))
        return [{"text":"create_token", "metadata":{"file_path":"src/auth.py","start_line":2,"end_line":2,"content_hash":"x","language":"Python"},"score":0.9}]
    monkeypatch.setattr(retriever,"query_repository",fake_query)
    files=[{"path":"src/auth.py","language":"Python","content":"create_token", "metadata":{"file_path":"src/auth.py","start_line":2,"end_line":2,"content_hash":"x","language":"Python"}}]
    hits=retriever.search("repo-one","create token",files,top_k=3,language="Python")
    assert calls==[("repo-one",{"language":"Python"})]
    assert hits and hits[0]["metadata"]["file_path"]=="src/auth.py"
