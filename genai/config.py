import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _default_model() -> str:
    provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    default = "gpt-4o-mini" if provider == "openai" else "llama-3.3-70b-versatile"
    return os.getenv("LLM_MODEL", default).strip()


@dataclass(frozen=True)
class Config:
    llm_provider: str = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    llm_model: str = field(default_factory=_default_model)
    embed_model: str = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2").strip()
    groq_api_key: str | None = os.getenv("GROQ_API_KEY")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    top_k: int = 4
    chunk_words: int = 220
    chunk_overlap: int = 40


config = Config()
