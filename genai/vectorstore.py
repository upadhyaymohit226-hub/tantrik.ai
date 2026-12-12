"""Small in-memory cosine-similarity index, isolated to one uploaded resume."""

from dataclasses import dataclass

import numpy as np

from genai.embeddings import embed_texts
from genai.resume_document import ResumeChunk


@dataclass(frozen=True)
class SearchResult:
    chunk: ResumeChunk
    score: float


class ResumeVectorStore:
    def __init__(self, chunks: list[ResumeChunk]) -> None:
        if not chunks:
            raise ValueError("Cannot build a resume index with no text chunks.")
        self.chunks = chunks
        self.vectors = embed_texts([chunk.text for chunk in chunks])

    def search(self, query: str, top_k: int = 4) -> list[SearchResult]:
        if not query.strip():
            return []
        query_vector = embed_texts([query])[0]
        scores = self.vectors @ query_vector
        indices = np.argsort(scores)[::-1][: max(1, top_k)]
        return [
            SearchResult(chunk=self.chunks[int(index)], score=float(scores[index]))
            for index in indices
        ]