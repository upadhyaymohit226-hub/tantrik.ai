"""Provider-aware chat completion client with actionable configuration errors."""

from typing import Any

from genai.config import config


class LLMConfigurationError(RuntimeError):
    """An LLM provider or credential is not configured correctly."""


class LLMServiceError(RuntimeError):
    """The configured LLM provider rejected or failed a request."""


def _client() -> tuple[Any, str]:
    provider = config.llm_provider
    if provider == "groq":
        if not config.groq_api_key:
            raise LLMConfigurationError(
                "GROQ_API_KEY is missing. Add your key to the project .env file, "
                "or set LLM_PROVIDER=openai and OPENAI_API_KEY instead."
            )
        try:
            from groq import Groq
        except ImportError as exc:
            raise LLMConfigurationError(
                "The Groq SDK is missing. Run `pip install -r requirements.txt`."
            ) from exc
        return Groq(api_key=config.groq_api_key), config.llm_model

    if provider == "openai":
        if not config.openai_api_key:
            raise LLMConfigurationError(
                "OPENAI_API_KEY is missing. Add your key to the project .env file "
                "and set LLM_PROVIDER=openai."
            )
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise LLMConfigurationError(
                "The OpenAI SDK is missing. Run `pip install -r requirements.txt`."
            ) from exc
        model = config.llm_model or "gpt-4o-mini"
        return OpenAI(api_key=config.openai_api_key), model

    raise LLMConfigurationError(
        f"Unsupported LLM_PROVIDER {provider!r}. Use 'groq' or 'openai' in .env."
    )


def chat(system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
    client, model = _client()
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )
        content = response.choices[0].message.content
    except Exception as exc:
        raise LLMServiceError(
            f"{config.llm_provider.title()} request failed for model {model!r}. "
            "Check the provider's API status, confirm that your key is active and "
            "billing is enabled, then verify LLM_MODEL in .env. To switch providers, "
            "set LLM_PROVIDER=openai and add OPENAI_API_KEY, or configure a new "
            "compatible model/key and restart the app."
        ) from exc

    if not isinstance(content, str) or not content.strip():
        raise LLMServiceError(
            f"{config.llm_provider.title()} returned an empty response. Please retry."
        )
    return content.strip()