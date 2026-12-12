import unittest
from unittest.mock import patch

from genai.RAG_pipeline import ResumeRAG
from genai.resume_document import ResumeChunk
from genai.vectorstore import SearchResult


class ResumeRAGTests(unittest.TestCase):
    @patch("genai.RAG_pipeline.chat", return_value="You built a search tool. [S1]")
    @patch("genai.RAG_pipeline.ResumeVectorStore")
    @patch("genai.RAG_pipeline.extract_resume", return_value=[(1, "Built a search tool.")])
    def test_answers_include_retrieved_page_context(
        self, _extract_resume, vectorstore_class, chat_mock
    ):
        vectorstore = vectorstore_class.return_value
        vectorstore.search.return_value = [
            SearchResult(ResumeChunk("Built a search tool.", "resume.pdf", 1), 0.9)
        ]
        rag = ResumeRAG("resume.pdf", b"unused by mocked extractor")

        answer, sources = rag.answer("What did I build?")

        self.assertIn("[S1; resume.pdf; page 1]", chat_mock.call_args.kwargs["user_prompt"])
        self.assertEqual(answer, "You built a search tool. [S1]")
        self.assertEqual(sources[0].chunk.page, 1)

    @patch("genai.RAG_pipeline.chat", return_value="It improved search.")
    @patch.object(
        ResumeRAG,
        "retrieve",
        return_value=[
            SearchResult(ResumeChunk("Improved search.", "resume.txt"), 0.9)
        ],
    )
    def test_answers_use_recent_chat_history(self, _retrieve, chat_mock):
        rag = ResumeRAG.__new__(ResumeRAG)
        rag.answer(
            "What was the result?",
            [{"role": "user", "content": "Tell me about the search project."}],
        )

        self.assertIn("Tell me about the search project.", chat_mock.call_args.kwargs["user_prompt"])

    @patch("genai.RAG_pipeline.chat", return_value="Here are questions")
    @patch.object(ResumeRAG, "retrieve", return_value=[])
    def test_rejects_quiz_response_that_is_not_json(self, _retrieve, _chat_mock):
        rag = ResumeRAG.__new__(ResumeRAG)
        with self.assertRaisesRegex(ValueError, "invalid quiz format"):
            rag.generate_quiz()


if __name__ == "__main__":
    unittest.main()
