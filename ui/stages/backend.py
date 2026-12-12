"""Adapters between stage UI, local resume parsing, and the RAG backend."""

import streamlit as st

from genai.RAG_pipeline import ResumeRAG
from genai.config import config
from genai.llm_client import LLMConfigurationError, LLMServiceError


def has_llm_credentials() -> bool:
    if config.llm_provider == "groq":
        return bool(config.groq_api_key)
    if config.llm_provider == "openai":
        return bool(config.openai_api_key)
    return False


def get_resume_rag() -> ResumeRAG:
    """Build the semantic index on first AI use, then reuse it for this session."""
    rag = st.session_state.get("resume_rag")
    if rag is None:
        rag = ResumeRAG(
            st.session_state["resume_filename"],
            st.session_state["resume_bytes"],
        )
        st.session_state["resume_rag"] = rag
    return rag


def show_ai_error(error: Exception) -> None:
    st.error(str(error))
    with st.expander("AI provider setup"):
        st.markdown(
            "Set `GROQ_API_KEY` in `.env`, or set `LLM_PROVIDER=openai` and "
            "`OPENAI_API_KEY` for OpenAI. Restart Streamlit after changing `.env`."
        )


AI_ERRORS = (LLMConfigurationError, LLMServiceError, RuntimeError, ValueError)
