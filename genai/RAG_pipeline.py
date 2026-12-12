"""Resume-grounded question answering and active-recall practice."""

import json
import re
from typing import Any

from genai.config import config
from genai.llm_client import chat
from genai.resume_document import ResumeChunk, chunk_resume, extract_resume
from genai.vectorstore import ResumeVectorStore, SearchResult


class ResumeRAG:
    def __init__(self, filename: str, content: bytes) -> None:
        pages = extract_resume(filename, content)
        self.resume_text = "\n".join(text for _, text in pages)
        self.chunks: list[ResumeChunk] = chunk_resume(
            pages,
            source=filename,
            chunk_words=config.chunk_words,
            overlap_words=config.chunk_overlap,
        )
        self.vectorstore = ResumeVectorStore(self.chunks)

    def retrieve(self, question: str, top_k: int | None = None) -> list[SearchResult]:
        return self.vectorstore.search(question, top_k or config.top_k)

    @staticmethod
    def _format_context(results: list[SearchResult]) -> str:
        return "\n\n".join(
            f"[S{index}; {result.chunk.source}"
            f"{f'; page {result.chunk.page}' if result.chunk.page is not None else ''}]\n"
            f"{result.chunk.text}"
            for index, result in enumerate(results, start=1)
        )

    def answer(
        self,
        question: str,
        conversation_history: list[dict[str, Any]] | None = None,
    ) -> tuple[str, list[SearchResult]]:
        results = self.retrieve(question)
        if not results:
            raise ValueError("Enter a question so I can search your resume.")
        history = [
            f"{message['role'].title()}: {message['content']}"
            for message in (conversation_history or [])[-6:]
            if message.get("role") in {"user", "assistant"}
            and isinstance(message.get("content"), str)
        ]
        conversation = (
            "Recent conversation:\n" + "\n".join(history) + "\n\n"
            if history
            else ""
        )
        response = chat(
            system_prompt=(
                "You are a patient resume-recall coach. Answer only from the provided "
                "resume excerpts. Never invent experience, dates, tools, or outcomes. "
                "If the resume does not contain the answer, say so plainly and suggest "
                "what the user could clarify. Cite factual claims using only source "
                "IDs included in the excerpts, such as [S1]. Keep answers concise, "
                "then add one short recall prompt."
            ),
            user_prompt=(
                f"{conversation}Resume excerpts:\n{self._format_context(results)}\n\n"
                f"User question: {question}"
            ),
            temperature=0.2,
        )
        return response, results

    def generate_quiz(self, question_count: int = 5) -> list[dict[str, str]]:
        count = min(max(1, question_count), 10)
        results = self.retrieve("projects skills achievements experience education", top_k=8)
        response = chat(
            system_prompt=(
                "You create accurate active-recall questions from resumes. Use only "
                "the provided excerpts; do not make up facts. Return only a JSON array "
                "of objects with string keys question, answer, hint, and source. The source "
                "must be one of the excerpt IDs. No markdown."
            ),
            user_prompt=(
                f"Create {count} varied questions that help the person remember their "
                "own projects, responsibilities, skills, and measurable outcomes. "
                "Every answer must be supported by an excerpt, and source must use "
                "the matching source ID.\n\nResume excerpts:\n"
                f"{self._format_context(results)}"
            ),
            temperature=0.4,
        )
        payload = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", response, flags=re.I)
        try:
            questions: Any = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "The model returned an invalid quiz format. Try generating the questions again."
            ) from exc
        if not isinstance(questions, list):
            raise ValueError("The model returned an invalid quiz format. Please retry.")
        validated: list[dict[str, str]] = []
        for item in questions:
            if not isinstance(item, dict):
                continue
            question = item.get("question")
            answer = item.get("answer")
            hint = item.get("hint", "Think about the context, your action, and a result.")
            source = item.get("source", "")
            if isinstance(question, str) and question.strip() and isinstance(answer, str) and answer.strip():
                hint_text = (
                    hint.strip()
                    if isinstance(hint, str) and hint.strip()
                    else "Think about the context, your action, and a result."
                )
                validated.append(
                    {
                        "question": question.strip(),
                        "answer": answer.strip(),
                        "hint": hint_text,
                        "source": str(source).strip(),
                    }
                )
        if not validated:
            raise ValueError("The model did not return usable quiz questions. Please retry.")
        return validated[:count]

    def get_feedback(self, job_description: str = "") -> str:
        results = self.retrieve("skills projects impact tools accomplishments", top_k=8)
        target = (
            f"\nTarget job description:\n{job_description[:8000]}"
            if job_description.strip()
            else ""
        )
        return chat(
            system_prompt=(
                "You are a constructive resume coach. Ground every observation in the "
                "provided resume excerpts. Do not claim the person lacks a skill merely "
                "because it is not written down. Separate observed evidence, missing "
                "evidence, and suggestions. Never invent achievements."
            ),
            user_prompt=(
                f"Review these resume excerpts and give: (1) two evidence-backed "
                "strengths, (2) up to three concrete improvements with examples of "
                "what information the person should add, and (3) if a target is "
                "provided, the most relevant missing keywords to verify honestly."
                f"{target}\n\nResume excerpts:\n{self._format_context(results)}"
            ),
            temperature=0.3,
        )