"""Resume data adapter with honest local fallbacks for disconnected demos.

Replace these adapter functions with a structured LLM backend while preserving the
same output keys used by the reveal and interview stages.
"""

import re
from typing import Any

from genai.skill_gap import (
    COMMON_RESUME_TERMS,
    SKILL_TERMS,
    analyze_keywords,
    improvement_suggestions,
)


RESUME_DATA_TEMPLATE: dict[str, Any] = {
    "filename": "",
    "target_description": "",
    "full_text": "",
    "page_count": 0,
    "skills": [],
    "experience": [],
    "soft_skills": [],
    "activities": [],
    "highlights": [],
    "keyword_findings": [],
    "improvements": [],
}

GENERATED_QUESTIONS_TEMPLATE: list[dict[str, str]] = [
    {
        "question": "Tell me about a project or responsibility from your resume.",
        "hint": "Describe the goal, your personal contribution, and one result.",
        "answer": "Use a specific, factual example from your resume.",
        "source": "Resume recall prompt",
    },
    {
        "question": "Which skill in your resume best demonstrates your strengths?",
        "hint": "Connect the skill to a project or piece of work.",
        "answer": "Support your response with an example from your resume.",
        "source": "Resume recall prompt",
    },
]

_ACTION_RE = re.compile(
    r"\b(?:built|led|improved|reduced|increased|delivered|designed|automated|"
    r"launched|created|managed|developed|implemented|achieved|saved)\b",
    re.IGNORECASE,
)
_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|percent|users|customers|hours|days|years|x)\b", re.I)
_DATE_RANGE_RE = re.compile(
    r"\b(?:19|20)\d{2}\s*(?:-|–|—|to)\s*(?:(?:19|20)\d{2}|present|current|now)\b",
    re.IGNORECASE,
)
_PEOPLE_SKILLS = {
    "leadership",
    "communication",
    "collaboration",
    "stakeholder management",
    "problem solving",
    "project management",
    "mentoring",
    "customer success",
    "product strategy",
}
_SECTION_RE = re.compile(
    r"^(?:professional )?experience|^employment|^extracurricular|^volunteer|"
    r"^awards|^activities|^leadership",
    re.IGNORECASE,
)


def _clean_lines(text: str) -> list[str]:
    return [
        re.sub(r"^\s*[-*•▪]\s*", "", line).strip()
        for line in text.splitlines()
        if line.strip()
    ]


def _skill_category(skill: str) -> str:
    if skill in _PEOPLE_SKILLS:
        return "people"
    if skill in {"machine learning", "deep learning", "RAG", "LLM", "generative AI", "NLP"}:
        return "ai"
    if skill in {"data analysis", "data visualization", "statistics", "A/B testing"}:
        return "data"
    return "technical"


def build_resume_data(
    filename: str,
    pages: list[tuple[int | None, str]],
    target_description: str = "",
) -> dict[str, Any]:
    """Create a factual, best-effort profile from the text extracted from a resume."""
    full_text = "\n".join(text for _, text in pages).strip()
    lines = _clean_lines(full_text)
    findings = analyze_keywords(full_text, " ".join(SKILL_TERMS))
    skills = [
        {
            "name": item.keyword,
            "mentions": item.mentions,
            "category": _skill_category(item.keyword),
        }
        for item in findings
        if item.mentions
    ]
    keyword_findings = analyze_keywords(full_text, target_description)
    common_findings = {
        finding.keyword: finding.mentions for finding in analyze_keywords(full_text)
    }
    soft_skills = [term for term in COMMON_RESUME_TERMS if common_findings.get(term)]

    highlights = [
        line[:240]
        for line in lines
        if (_ACTION_RE.search(line) or _METRIC_RE.search(line)) and len(line) > 24
    ][:5]
    if not highlights:
        highlights = [line[:240] for line in lines if len(line) > 35][:5]

    experience: list[dict[str, str]] = []
    for index, line in enumerate(lines):
        date_match = _DATE_RANGE_RE.search(line)
        if not date_match:
            continue
        impact = next(
            (
                candidate
                for candidate in lines[index + 1 : index + 5]
                if _ACTION_RE.search(candidate) or _METRIC_RE.search(candidate)
            ),
            "No separate impact statement detected in the extracted text.",
        )
        experience.append(
            {
                "role": _DATE_RANGE_RE.sub("", line).strip(" -–—|,") or line,
                "company": "As written in resume",
                "duration": date_match.group(),
                "impact": impact[:240],
            }
        )

    activity_lines: list[str] = []
    in_activity_section = False
    for line in lines:
        is_all_caps_heading = bool(re.match(r"^[A-Z][A-Z\s&/]{2,}$", line))
        if _SECTION_RE.search(line) or is_all_caps_heading:
            in_activity_section = bool(
                re.search(r"extracurricular|volunteer|awards|activities|leadership", line, re.I)
            )
            continue
        if in_activity_section:
            activity_lines.append(line[:200])
    return {
        **RESUME_DATA_TEMPLATE,
        "filename": filename,
        "target_description": target_description,
        "full_text": full_text,
        "page_count": sum(page is not None for page, _ in pages),
        "skills": skills,
        "experience": experience[:6],
        "soft_skills": soft_skills,
        "activities": activity_lines[:8],
        "highlights": highlights,
        "keyword_findings": [
            {
                "keyword": item.keyword,
                "mentions": item.mentions,
                "status": item.status,
            }
            for item in keyword_findings
        ],
        "improvements": improvement_suggestions(full_text, keyword_findings),
    }


def build_fallback_questions(
    resume_data: dict[str, Any],
    question_count: int = 5,
) -> list[dict[str, str]]:
    """Create clearly labeled practice prompts using only extracted resume facts."""
    highlights = resume_data.get("highlights", [])
    prompts = (
        "Tell me the story behind this resume highlight: {highlight}",
        "What was your specific contribution to this resume detail: {highlight}",
        "What evidence supports the impact described here: {highlight}",
        "How would you explain this experience clearly in an interview: {highlight}",
        "What skill does this resume detail demonstrate: {highlight}",
    )
    questions: list[dict[str, str]] = []
    for index in range(max(1, question_count)):
        if highlights:
            highlight = highlights[index % len(highlights)]
            questions.append(
                {
                    "question": prompts[index % len(prompts)].format(highlight=highlight),
                    "hint": "Explain the context, your specific action, and a result you can verify.",
                    "answer": highlight,
                    "source": resume_data.get("filename", "Uploaded resume"),
                }
            )
        else:
            template = GENERATED_QUESTIONS_TEMPLATE[index % len(GENERATED_QUESTIONS_TEMPLATE)]
            questions.append(dict(template))
    return questions
