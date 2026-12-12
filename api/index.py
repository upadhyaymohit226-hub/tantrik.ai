import os
import re
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from genai.llm_client import (
    LLMConfigurationError,
    LLMServiceError,
    chat,
)
from genai.resume_document import chunk_resume, extract_resume
from genai.skill_gap import analyze_keywords, improvement_suggestions
from ui.stages.mock_data import build_resume_data, build_fallback_questions


app = FastAPI(
    title="Tantrik AI",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# Some Vercel/Python ASGI discovery paths also look for this conventional alias.
application = app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_UPLOAD_BYTES = 4 * 1024 * 1024
PUBLIC_INDEX = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public", "index.html")


class TextRequest(BaseModel):
    filename: str = "resume.txt"
    text: str


class ChatRequest(TextRequest):
    question: str
    history: list[dict[str, str]] = []


class QuizRequest(TextRequest):
    count: int = 5


@app.get("/", include_in_schema=False)
def root() -> FileResponse:
    return FileResponse(PUBLIC_INDEX)


@app.get("/api/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.post("/api/parse")
async def parse_resume(
    resume: UploadFile = File(...),
    target_role: str = Form(default=""),
) -> dict[str, Any]:
    content = await resume.read()
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Please upload a resume smaller than 4 MB.")
    try:
        pages = extract_resume(resume.filename or "resume.txt", content)
        data = build_resume_data(resume.filename or "resume.txt", pages, target_role)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return data


def _retrieve_chunks(text: str, query: str, limit: int = 4) -> list[dict[str, str]]:
    words = re.findall(r"[a-z0-9+#.]+", f"{query} {text}".lower())
    query_terms = set(re.findall(r"[a-z0-9+#.]+", query.lower()))
    chunks = chunk_resume([(None, text)], source="resume", chunk_words=220, overlap_words=40)
    scored: list[tuple[float, str]] = []
    for chunk in chunks:
        chunk_terms = set(re.findall(r"[a-z0-9+#.]+", chunk.text.lower()))
        overlap = len(query_terms & chunk_terms)
        score = float(overlap) / max(1, len(query_terms))
        scored.append((score, chunk.text))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [{"text": text_value[:2200]} for score, text_value in scored[:limit] if score > 0 or not query_terms]


@app.post("/api/analyze")
def analyze(request: TextRequest) -> dict[str, Any]:
    findings = analyze_keywords(request.text)
    return {
        "findings": [
            {
                "keyword": item.keyword,
                "mentions": item.mentions,
                "status": item.status,
            }
            for item in findings
        ],
        "improvements": improvement_suggestions(request.text, findings),
    }


@app.post("/api/chat")
def chat_resume(request: ChatRequest) -> dict[str, Any]:
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Enter a question.")
    excerpts = _retrieve_chunks(request.text, request.question)
    if not excerpts:
        raise HTTPException(status_code=422, detail="No relevant resume text was found.")

    context = "\n\n".join(
        f"[S{index}] {excerpt['text']}"
        for index, excerpt in enumerate(excerpts, start=1)
    )
    history = "\n".join(
        f"{message.get('role', 'user').title()}: {message.get('content', '')}"
        for message in request.history[-6:]
    )
    try:
        answer = chat(
            system_prompt=(
                "You are a patient resume-recall coach. Answer only from the provided "
                "resume excerpts. Never invent experience, dates, tools, or outcomes. "
                "Cite factual claims with source IDs such as [S1]. Keep answers concise "
                "and end with one short recall prompt."
            ),
            user_prompt=(
                f"Recent conversation:\n{history}\n\nResume excerpts:\n{context}\n\n"
                f"User question: {request.question}"
            ),
            temperature=0.2,
        )
    except (LLMConfigurationError, LLMServiceError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"answer": answer, "sources": [f"{request.filename}, S{index}" for index in range(1, len(excerpts) + 1)]}


@app.post("/api/quiz")
def quiz(request: QuizRequest) -> dict[str, Any]:
    count = min(max(1, request.count), 10)
    data = build_resume_data(request.filename, [(None, request.text)])
    return {"questions": build_fallback_questions(data, count)}
