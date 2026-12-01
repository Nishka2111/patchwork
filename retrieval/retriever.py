"""Hybrid semantic and lexical retrieval with simple context expansion."""
from collections import Counter
import re
from vectorstore.chroma_manager import query_repository

def _tokens(text: str) -> list[str]:
    # Split snake_case, camelCase, punctuation, and ordinary prose consistently.
    normalized=re.sub(r"([a-z0-9])([A-Z])",r"\1 \2",text)
    return [token.lower() for token in re.findall(r"[A-Za-z0-9]+",normalized) if len(token)>1]

def lexical_search(files: list[dict], query: str, top_k: int=8, file_filter: str="", language: str="") -> list[dict]:
    terms=set(_tokens(query))
    found=[]
    for f in files:
        if file_filter and file_filter.lower() not in f["path"].lower(): continue
        if language and language.lower()!=f.get("language","").lower(): continue
        content=f.get("content","")
        words=Counter(_tokens(content))
        score=sum(words[t] for t in terms)
        if score: found.append({"text":content[:12000],"metadata":f["metadata"],"score":score/(score+4),"method":"keyword"})
    return sorted(found,key=lambda x:x["score"],reverse=True)[:top_k]

def search(repository_id: str, query: str, files: list[dict], top_k: int=8, file_filter: str="", language: str="") -> list[dict]:
    semantic=[]
    try:
        where={"language":language} if language else None
        semantic=query_repository(repository_id,query,max(top_k*3,top_k),where)
        if file_filter: semantic=[x for x in semantic if file_filter.lower() in x["metadata"].get("file_path","").lower()]
        for item in semantic: item["method"]="semantic"
    except Exception as exc:
        # Keyword search stays usable when embeddings are unavailable; UI reports index status separately.
        semantic=[]
    lexical=lexical_search(files,query,top_k*2,file_filter,language)
    # Reciprocal-rank fusion makes both exact identifiers and natural-language matches useful.
    scores={}; items={}
    for group in (semantic,lexical):
        for rank,item in enumerate(group,1):
            key=(item["metadata"].get("file_path"),item["metadata"].get("start_line"),item["metadata"].get("content_hash"))
            scores[key]=scores.get(key,0)+1/(40+rank)
            items[key]=item
    return [dict(items[k],score=round(scores[k],4)) for k in sorted(scores,key=scores.get,reverse=True)[:top_k]]
