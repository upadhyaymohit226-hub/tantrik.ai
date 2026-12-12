"""Resume reveal cards, keyword audit, and the resume-grounded chat stage."""

import html

import streamlit as st

from ui.chat_manager import render_chat_manager
from ui.stages.backend import AI_ERRORS, get_resume_rag, show_ai_error
from ui.stages.navigation import reset_to_home, set_stage


def _render_skill_chips(skills: list[dict[str, object]]) -> str:
    if not skills:
        return "<p>No skills from the built-in keyword list were detected.</p>"
    chips = []
    for skill in skills:
        name = html.escape(str(skill.get("name", "")))
        category = html.escape(str(skill.get("category", "technical")))
        chips.append(f"<span class='chip chip-{category}'>{name}</span>")
    return "<div class='chip-row'>" + "".join(chips) + "</div>"


def _render_experience(experience: list[dict[str, str]]) -> str:
    if not experience:
        return (
            "<p>No date-formatted role entries were detected. "
            "Review your original resume for role dates and impact details.</p>"
        )
    entries = []
    for item in experience:
        entries.append(
            "<li><strong>"
            + html.escape(item["role"])
            + "</strong><span class='timeline-meta'>"
            + html.escape(item["company"])
            + " · "
            + html.escape(item["duration"])
            + "</span><p>"
            + html.escape(item["impact"])
            + "</p></li>"
        )
    return "<ol class='timeline'>" + "".join(entries) + "</ol>"


def _render_activities(data: dict[str, object]) -> str:
    soft_skills = data["soft_skills"]
    activities = data["activities"]
    badges = "".join(
        f"<span class='chip chip-people'>{html.escape(str(skill))}</span>"
        for skill in soft_skills
    )
    activity_list = "".join(
        f"<li>{html.escape(str(activity))}</li>" for activity in activities
    )
    if not badges:
        badges = "<span class='muted'>No common communication or leadership terms detected.</span>"
    if not activity_list:
        activity_list = "<li>No extracurricular section was detected in the extracted text.</li>"
    return (
        "<div class='chip-row'>"
        + badges
        + "</div><ul class='activity-list'>"
        + activity_list
        + "</ul>"
    )


def _render_chat() -> None:
    st.markdown("<div class='stage-kicker'>YOUR RESUME TUTOR</div>", unsafe_allow_html=True)
    st.subheader("Ask anything about your experience")
    st.caption(
        "Answers retrieve relevant resume passages, cite the source, and keep recent "
        "turns in the selected chat."
    )
    chats = st.session_state["chats"]
    active_chat = chats[st.session_state["active_chat_id"]]
    if not active_chat["messages"]:
        with st.chat_message("assistant"):
            st.markdown(
                "I’m ready when you are. Ask about a project, skill, result, timeline, "
                "or the story behind a resume bullet."
            )
    for message in active_chat["messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("sources"):
                st.caption("Sources: " + " · ".join(message["sources"]))

    question = st.chat_input("Ask Tantrik AI about your resume...")
    if not question:
        return
    if active_chat["title"] == "New chat":
        active_chat["title"] = question.strip()[:42] or "Resume chat"
    previous_messages = list(active_chat["messages"])
    active_chat["messages"].append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Finding the right passages in your resume..."):
                rag = get_resume_rag()
                answer, sources = rag.answer(question, previous_messages)
            st.markdown(answer)
            source_labels = list(
                dict.fromkeys(
                    f"{result.chunk.source}"
                    + (f", page {result.chunk.page}" if result.chunk.page else "")
                    for result in sources
                )
            )
            st.caption("Sources: " + " · ".join(source_labels))
            active_chat["messages"].append(
                {"role": "assistant", "content": answer, "sources": source_labels}
            )
            st.rerun()
        except AI_ERRORS as exc:
            show_ai_error(exc)


def render_reveal() -> None:
    """Render detected resume evidence without inventing missing profile details."""
    data = st.session_state["resume_data"]
    with st.sidebar:
        st.markdown("## 🔮 Tantrik AI")
        st.caption(f"Resume: {data['filename']}")
        st.caption("Chats stay in this browser session.")
        render_chat_manager()

    back_col, home_col = st.columns(2)
    with back_col:
        st.button(
            "← Back to upload",
            on_click=set_stage,
            args=("upload",),
            key="reveal_back",
        )
    with home_col:
        st.button(
            "⌂ Home",
            on_click=reset_to_home,
            key="reveal_home",
        )

    st.markdown(
        "<div class='stage-kicker'>THE REVEAL · "
        + html.escape(str(data["filename"]))
        + "</div>",
        unsafe_allow_html=True,
    )
    st.title("Your story, brought into focus")
    st.caption(
        f"{len(data['full_text'].split())} words · "
        f"{data['page_count'] or 'Page count unavailable'} pages detected · "
        "Evidence extracted from your uploaded resume"
    )

    first, second, third = st.columns(3)
    with first:
        with st.container(border=True):
            st.markdown(
                "<div class='reveal-card card-one'><div class='card-eyebrow'>01 · CAPABILITY</div>"
                "<h3>🧠 Skills</h3>"
                + _render_skill_chips(data["skills"])
                + "</div>",
                unsafe_allow_html=True,
            )
    with second:
        with st.container(border=True):
            st.markdown(
                "<div class='reveal-card card-two'><div class='card-eyebrow'>02 · EXPERIENCE</div>"
                "<h3>💼 Experience</h3>"
                + _render_experience(data["experience"])
                + "</div>",
                unsafe_allow_html=True,
            )
    with third:
        with st.container(border=True):
            st.markdown(
                "<div class='reveal-card card-three'><div class='card-eyebrow'>03 · BEYOND THE ROLE</div>"
                "<h3>🌟 Communication & activities</h3>"
                + _render_activities(data)
                + "</div>",
                unsafe_allow_html=True,
            )

    with st.expander("Keyword gaps & improvement ideas"):
        findings = data["keyword_findings"]
        missing = [item["keyword"] for item in findings if item["status"] == "Not found"]
        weak = [item["keyword"] for item in findings if item["status"] == "Mentioned once"]
        repeated = [item["keyword"] for item in findings if item["status"] == "Repeated"]
        if data.get("target_description"):
            st.caption("Compared against the target role provided during upload.")
        else:
            st.caption("Add a target role during upload for a role-specific comparison.")
        metric_cols = st.columns(3)
        metric_cols[0].metric("Repeated evidence", len(repeated))
        metric_cols[1].metric("Mentioned once", len(weak))
        metric_cols[2].metric("Not found", len(missing))
        if findings:
            st.dataframe(findings, use_container_width=True, hide_index=True)
        for suggestion in data["improvements"]:
            st.markdown(f"- {suggestion}")

    highlights = data["highlights"]
    if highlights:
        highlight_items = "".join(
            "<li>✅ Strongest evidence: "
            + html.escape(str(highlight))
            + "</li>"
            for highlight in highlights[:5]
        )
    else:
        highlight_items = (
            "<li>No clear impact bullets were detected. Add specific actions and "
            "verifiable outcomes to strengthen the resume.</li>"
        )
    with st.container(border=True):
        st.markdown(
            "<section class='summary-card'><h3>What Stands Out</h3><ul>"
            + highlight_items
            + "</ul></section>",
            unsafe_allow_html=True,
        )

    if st.button("🎤 Start Mock Interview", type="primary", use_container_width=True):
        st.session_state.stage = "quiz"
        st.session_state.questions = []
        st.session_state.q_index = 0
        st.session_state.answers = []
        st.session_state.last_feedback = None
        st.rerun()

    st.divider()
    _render_chat()
