"""Central application settings loaded from environment variables."""
import os
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict

load_dotenv()

class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    groq_base_url: str = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
    groq_timeout_seconds: int = int(os.getenv("GROQ_TIMEOUT_SECONDS", "45"))
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    chroma_path: str = os.getenv("CHROMA_PATH", "./data/chroma")
    repository_path: str = os.getenv("REPOSITORY_PATH", "./data/repositories")
    max_repository_size_mb: int = int(os.getenv("MAX_REPOSITORY_SIZE_MB", "100"))
    max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "2"))
    max_files: int = int(os.getenv("MAX_FILES", "100000"))
    max_agent_iterations: int = int(os.getenv("MAX_AGENT_ITERATIONS", "8"))
    top_k: int = int(os.getenv("TOP_K", "8"))

settings = Settings()
