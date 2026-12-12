"""Transparent, local resume keyword and evidence checks."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class KeywordFinding:
    keyword: str
    mentions: int
    status: str


SKILL_TERMS: tuple[str, ...] = (
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "SQL", "R",
    "Go", "Rust", "React", "Node.js", "HTML", "CSS", "REST API", "GraphQL",
    "Docker", "Kubernetes", "AWS", "Azure", "Google Cloud", "CI/CD", "Git",
    "Linux", "PostgreSQL", "MongoDB", "Redis", "Spark", "Airflow",
    "machine learning", "deep learning", "natural language processing", "NLP",
    "large language models", "LLM", "generative AI", "RAG", "fine-tuning",
    "prompt engineering", "PyTorch", "TensorFlow", "scikit-learn",
    "data analysis", "data visualization", "statistics", "A/B testing",
    "leadership", "communication", "collaboration", "stakeholder management",
    "problem solving", "project management", "mentoring", "automation",
    "optimization", "customer success", "product strategy",
)

COMMON_RESUME_TERMS: tuple[str, ...] = (
    "leadership", "communication", "collaboration", "problem solving",
    "stakeholder management", "project management", "automation",
    "optimization", "mentoring",
)

_TERM_ALIASES = {
    "large language models": ("large language models", "large language model", "llms"),
    "generative AI": ("generative ai", "genai", "gen ai"),
    "natural language processing": ("natural language processing", "nlp"),
    "machine learning": ("machine learning", "ml"),
    "problem solving": ("problem solving", "problem-solving"),
    "Google Cloud": ("google cloud", "gcp"),
    "scikit-learn": ("scikit-learn", "sklearn"),
    "Node.js": ("node.js", "nodejs"),
    "CI/CD": ("ci/cd", "continuous integration", "continuous deployment"),
}


def _occurrences(text: str, keyword: str) -> int:
    aliases = _TERM_ALIASES.get(keyword, (keyword.lower(),))
    count = 0
    for alias in aliases:
        pattern = rf"(?<!\w){re.escape(alias)}(?!\w)"
        count += len(re.findall(pattern, text, flags=re.IGNORECASE))
    return count


def analyze_keywords(resume_text: str, job_description: str = "") -> list[KeywordFinding]:
    """Compare only relevant taxonomy terms and report how often each is evidenced."""
    taxonomy = SKILL_TERMS if job_description.strip() else COMMON_RESUME_TERMS
    relevant = [
        term
        for term in taxonomy
        if not job_description.strip() or _occurrences(job_description, term) > 0
    ]
    findings: list[KeywordFinding] = []
    for term in relevant:
        mentions = _occurrences(resume_text, term)
        findings.append(
            KeywordFinding(
                keyword=term,
                mentions=mentions,
                status="Not found" if mentions == 0 else "Mentioned once" if mentions == 1 else "Repeated",
            )
        )
    return findings


def improvement_suggestions(resume_text: str, findings: list[KeywordFinding]) -> list[str]:
    suggestions: list[str] = []
    missing = [finding.keyword for finding in findings if finding.mentions == 0]
    once = [finding.keyword for finding in findings if finding.mentions == 1]
    if missing:
        suggestions.append(
            "Verify these relevant terms against your real experience before adding them: "
            + ", ".join(missing[:8])
            + ("…" if len(missing) > 8 else "")
            + ". Add them only where you can support them with a project or example."
        )
    if once:
        suggestions.append(
            "Add a second concrete example or describe the result for: "
            + ", ".join(once[:6])
            + ("…" if len(once) > 6 else "")
            + ". A single mention can be easy for a recruiter to overlook."
        )
    if not re.search(r"\b\d+(?:\.\d+)?\s*(?:%|percent|users|customers|hours|days|weeks|months|years|x)\b", resume_text, re.I):
        suggestions.append(
            "Look for truthful scale or outcomes to quantify (time saved, users served, "
            "quality improved, or revenue/latency change). Do not estimate metrics you cannot verify."
        )
    if not re.search(r"\b(?:built|led|improved|reduced|increased|delivered|designed|automated|launched|created)\b", resume_text, re.I):
        suggestions.append(
            "Lead experience bullets with specific action verbs, then state your contribution "
            "and the result rather than listing responsibilities alone."
        )
    if not suggestions:
        suggestions.append(
            "Your resume has repeat evidence for the checked terms. Keep each claim tied "
            "to a specific project, action, and verifiable outcome."
        )
    return suggestions