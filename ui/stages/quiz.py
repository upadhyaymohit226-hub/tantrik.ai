"""Resume-grounded mock interview and clearly labeled demo feedback."""

import re
import streamlit as st

from ui.stages.backend import AI_ERRORS, get_resume_rag, has_llm_credentials, show_ai_error
from ui.stages.mock_data import build_fallback_questions
from ui.stages.navigation import reset_to_home, set_stage


QUESTION_COUNT = 5
_STOP_WORDS = {
    "about", "after", "also", "and", "are", "because", "been", "being", "but",
    "from", "have", "into", "that", "the", "their", "them", "then", "there",
    "this", "through", "used", "using", "was", "were", "what", "when", "where",
    "which", "with", "your",
}


def _demo_feedback(answer: str, reference: str) -> dict[str, object]:
    reference_words = {
        word for word in re.findall(r"[a-z0-9]+", reference.lower())
        if len(word) > 2 and word not in _STOP_WORDS
    }
    answer_words = set(re.findall(r"[a-z0-9]+", answer.lower()))
    overlap = len(reference_words & answer_words) / max(1, len(reference_words))
    score = min(10, round(overlap * 10))
    if score >= 7:
        lines = (
            "You recalled several details that appear in the resume.",
            "For interview polish, make your personal contribution and impact explicit.",
        )
    elif score >= 4:
        lines = (
            "You recalled some details; review the suggested answer for what you missed.",
            "Add a clear action and one result you can verify from your experience.",
        )
    else:
        lines = (
            "This demo score reflects limited word overlap, not your interview ability.",
            "Use the hint, then rehearse the story in your own words.",
        )
    return {"score": score, "lines": lines}


def _load_questions() -> None:
    if st.session_state.get("questions"):
        return
    fallback = build_fallback_questions(st.session_state["resume_data"], QUESTION_COUNT)
    if not has_llm_credentials():
        st.session_state["questions"] = fallback
        st.session_state["question_source"] = "resume-text fallback"
        return
    try:
        with st.spinner("Tailoring interview questions to your resume..."):
            questions = get_resume_rag().generate_quiz(QUESTION_COUNT)
        if len(questions) < QUESTION_COUNT:
            questions.extend(fallback[: QUESTION_COUNT - len(questions)])
        st.session_state["questions"] = questions[:QUESTION_COUNT]
        st.session_state["question_source"] = "AI-generated from retrieved resume evidence"
    except AI_ERRORS as exc:
        show_ai_error(exc)
        st.session_state["questions"] = fallback
        st.session_state["question_source"] = "resume-text fallback"


def _render_last_feedback() -> None:
    feedback = st.session_state.get("last_feedback")
    if not feedback:
        return
    with st.container(border=True):
        st.markdown(
            f"### ✨ AI Feedback · Demo score {feedback['score']}/10"
        )
        st.caption("Practice-only lexical overlap estimate; not an AI quality assessment.")
        for line in feedback["lines"]:
            st.markdown(f"- {line}")


def render_quiz() -> None:
    """Render one interview question, then record answer and demo feedback."""
    _load_questions()
    questions = st.session_state["questions"]
    question_index = st.session_state.get("q_index", 0)
    if question_index >= len(questions):
        st.session_state.stage = "result"
        st.rerun()
        return

    back_col, home_col = st.columns(2)
    with back_col:
        st.button(
            "← Back to resume",
            on_click=set_stage,
            args=("reveal",),
            key="quiz_back",
        )
    with home_col:
        st.button(
            "× Cancel · Home",
            on_click=reset_to_home,
            key="quiz_home",
        )

    st.markdown("<div class='stage-kicker'>THE INTERVIEW · "
                f"QUESTION {question_index + 1} OF {len(questions)}</div>",
                unsafe_allow_html=True)
    st.title("Face the Interviewer")
    st.markdown(
        "<p class='stage-subtitle'>Industry-level questions tailored to YOUR resume.</p>",
        unsafe_allow_html=True,
    )
    st.progress(
        question_index / len(questions),
        text=f"Question {question_index + 1} of {len(questions)}",
    )
    _render_last_feedback()

    question = questions[question_index]
    with st.chat_message("assistant", avatar="🔮"):
        st.markdown(question["question"])
    with st.expander("💡 Hint"):
        st.write(question.get("hint", "Think about the context, your action, and a result."))
    answer = st.text_area(
        "Your answer",
        key=f"ans_{question_index}",
        height=160,
        placeholder="Write the answer you would give in an interview...",
    )
    st.caption(
        f"Question source: {st.session_state.get('question_source', 'resume-text fallback')}"
    )
    if st.button("Submit Answer", type="primary", use_container_width=True):
        if not answer.strip():
            st.warning("Add an answer before submitting.")
            return
        feedback = _demo_feedback(answer, question["answer"])
        st.session_state["answers"].append(
            {
                "question": question["question"],
                "response": answer.strip(),
                "reference_answer": question["answer"],
                "source": question.get("source", ""),
                "score": feedback["score"],
                "feedback": feedback["lines"],
            }
        )
        st.session_state["last_feedback"] = feedback
        st.session_state["q_index"] = question_index + 1
        if st.session_state["q_index"] >= len(questions):
            st.session_state.stage = "result"
        st.rerun()
