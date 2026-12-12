import unittest
from unittest.mock import patch

from genai.llm_client import LLMConfigurationError, _client


class LLMClientTests(unittest.TestCase):
    def test_groq_without_key_has_openai_switch_instructions(self):
        with patch(
            "genai.llm_client.config",
            type(
                "Settings",
                (),
                {
                    "llm_provider": "groq",
                    "groq_api_key": None,
                    "openai_api_key": None,
                    "llm_model": "llama-test",
                },
            )(),
        ):
            with self.assertRaisesRegex(LLMConfigurationError, "LLM_PROVIDER=openai"):
                _client()

    def test_rejects_unknown_provider(self):
        with patch(
            "genai.llm_client.config",
            type("Settings", (), {"llm_provider": "other"})(),
        ):
            with self.assertRaisesRegex(LLMConfigurationError, "groq.*openai"):
                _client()


if __name__ == "__main__":
    unittest.main()
