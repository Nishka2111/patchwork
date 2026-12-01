"""Lazy local Sentence Transformers embeddings."""
from functools import lru_cache
from config.settings import settings

@lru_cache(maxsize=1)
def _model():
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(settings.embedding_model)
    except Exception as exc:
        raise RuntimeError(f"Could not initialize local embedding model '{settings.embedding_model}': {exc}") from exc

def embed_texts(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    if not texts: return []
    try:
        vectors = _model().encode(texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
        return vectors.tolist()
    except Exception as exc:
        raise RuntimeError(f"Local embedding failed: {exc}") from exc
