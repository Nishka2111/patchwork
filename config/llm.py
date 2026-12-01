"""Groq OpenAI-compatible chat model factory with bounded retries."""
from functools import lru_cache
from config.settings import settings

@lru_cache(maxsize=1)
def get_chat_model():
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured. Add it to .env to enable investigations.")
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as exc:
        raise RuntimeError("Install project dependencies to enable the Groq model.") from exc
    return ChatOpenAI(
        model=settings.groq_model,
        api_key=settings.groq_api_key,
        base_url=settings.groq_base_url,
        timeout=settings.groq_timeout_seconds,
        max_retries=2,
        temperature=0.1,
    )

def model_status() -> tuple[bool, str]:
    if not settings.groq_api_key:
        return False, "Add GROQ_API_KEY to .env to enable the investigation agent."
    return True, f"Configured · {settings.groq_model}"
