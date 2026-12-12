"""Interview score, review notes, retry, and report download."""

import streamlit as st

from ui.stages.navigation import reset_to_home, set_stage


def _retry_interview() -> None:
    st.session_state["q_index"] = 0
    st.session_state["answers"] = []
    st.session_state["last_feedback"] = None
    st.session_state["celebrated"] = False
    st.session_state["stage"] = "quiz"
    for key in list(st.session_state.keys()):
        if key.startswith("ans_"):
            st.session_state.pop(key, None)


def _build_report() -> str:
    answers = st.session_state.get("answers", [])
    total = sum(item["score"] for item in answers)
    lines = [
        "TANTRIK AI · MOCK INTERVIEW PRACTICE REPORT",
        f"Resume: {st.session_state.get('resume_filename', 'Uploaded resume')}",
        f"Practice score: {total}/50 (demo lexical-overlap estimate)",
        "",
        "This score is a practice aid, not a measure of interview ability.",
    ]
    for index, item in enumerate(answers, start=1):
        lines.extend(
            [
                "",
                f"QUESTION {index}: {item['question']}",
                f"YOUR ANSWER: {item['response']}",
                f"DEMO SCORE: {item['score']}/10",
                f"RESUME REFERENCE: {item['reference_answer']}",
            ]
        )
        if item.get("source"):
            lines.append(f"SOURCE: {item['source']}")
    return "\n".join(lines)


def render_result() -> None:
    answers = st.session_state.get("answers", [])
    total = sum(item["score"] for item in answers)
    if not st.session_state.get("celebrated"):
        st.balloons()
        st.session_state["celebrated"] = True

    st.markdown("<div class='stage-kicker'>THE READING · YOUR PRACTICE SUMMARY</div>", unsafe_allow_html=True)
    st.title("Your story is getting sharper")
    st.markdown(
        "<p class='stage-subtitle'>Every rehearsal makes your experience easier to recall and explain.</p>",
        unsafe_allow_html=True,
    )
    st.metric("Interview Score · Demo practice", f"{total}/50")
    st.caption(
        "The score is based on word overlap with resume evidence. It is not an AI "
        "quality rating or a measure of your interview ability."
    )

    last_feedback = st.session_state.get("last_feedback")
    if last_feedback:
        with st.container(border=True):
            st.markdown(
                f"### ✨ AI Feedback · Demo score {last_feedback['score']}/10"
            )
            st.caption("Practice-only lexical overlap estimate.")
            for line in last_feedback["lines"]:
                st.markdown(f"- {line}")

    for index, item in enumerate(answers, start=1):
        with st.expander(f"Question {index} · Demo score {item['score']}/10"):
            st.markdown(f"**Interviewer:** {item['question']}")
            st.markdown(f"**Your answer:** {item['response']}")
            st.markdown(f"**Resume reference:** {item['reference_answer']}")
            for line in item["feedback"]:
                st.markdown(f"- {line}")

    retry_col, download_col = st.columns(2)
    with retry_col:
        st.button(
            "↻ Retry interview",
            use_container_width=True,
            type="primary",
            on_click=_retry_interview,
        )
    with download_col:
        st.download_button(
            "⬇ Download report",
            data=_build_report(),
            file_name="tantrik-ai-interview-report.txt",
            mime="text/plain",
            use_container_width=True,
        )

    resume_col, home_col = st.columns(2)
    with resume_col:
        st.button(
            "← Back to resume",
            on_click=set_stage,
            args=("reveal",),
            key="result_back",
        )
    with home_col:
        st.button(
            "⌂ Home",
            on_click=reset_to_home,
            key="result_home",
        )
