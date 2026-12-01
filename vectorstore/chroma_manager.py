"""Persistent Chroma repository index."""
from functools import lru_cache
from pathlib import Path
from config.settings import settings
from embeddings.embedding_service import embed_texts

@lru_cache(maxsize=1)
def _client():
    try:
        import chromadb
        Path(settings.chroma_path).mkdir(parents=True, exist_ok=True)
        return chromadb.PersistentClient(path=settings.chroma_path)
    except Exception as exc:
        raise RuntimeError(f"Could not initialize ChromaDB: {exc}") from exc

def _collection(repository_id: str):
    # Hashed identifiers keep collection names valid and repository data isolated.
    import hashlib
    name="repo_"+hashlib.sha1(repository_id.encode()).hexdigest()[:24]
    return _client().get_or_create_collection(name=name, metadata={"repository_id":repository_id,"hnsw:space":"cosine"})

def replace_repository(repository_id: str, chunks: list[dict], batch_size: int = 64) -> None:
    client=_client(); name="repo_"+__import__("hashlib").sha1(repository_id.encode()).hexdigest()[:24]
    try: client.delete_collection(name)
    except Exception: pass
    col=_collection(repository_id)
    for offset in range(0,len(chunks),batch_size):
        batch=chunks[offset:offset+batch_size]
        docs=[x["text"] for x in batch]
        ids=[f"{x['metadata']['file_path']}:{x['metadata']['start_line']}:{x['metadata']['content_hash'][:12]}" for x in batch]
        metas=[]
        for x in batch:
            meta={k:v for k,v in x["metadata"].items() if v is not None}
            # Chroma metadata accepts scalar values only.
            metas.append({k:v for k,v in meta.items() if isinstance(v,(str,int,float,bool))})
        col.add(ids=ids,documents=docs,metadatas=metas,embeddings=embed_texts(docs))

def query_repository(repository_id: str, query: str, top_k: int=8, where: dict|None=None) -> list[dict]:
    try: col=_collection(repository_id)
    except Exception: return []
    if col.count()==0: return []
    query_where={"repository_id":repository_id}
    if where: query_where.update(where)
    result=col.query(query_embeddings=embed_texts([query]),n_results=min(top_k,col.count()),where=query_where,include=["documents","metadatas","distances"])
    output=[]
    for doc,meta,distance in zip(result["documents"][0],result["metadatas"][0],result["distances"][0]):
        output.append({"text":doc,"metadata":meta,"score":round(1-float(distance),4)})
    return output

def delete_repository(repository_id: str) -> None:
    import hashlib
    try: _client().delete_collection("repo_"+hashlib.sha1(repository_id.encode()).hexdigest()[:24])
    except Exception: pass
