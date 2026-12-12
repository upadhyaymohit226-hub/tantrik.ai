"""Resume upload, local extraction, and reveal-stage transition."""

import time

import streamlit as st

from genai.resume_document import extract_resume
from ui.chat_manager import initialize_chats
from ui.stages.mock_data import build_resume_data
from ui.stages.navigation import set_stage


MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def render_upload() -> None:
    """Parse a PDF or DOCX in memory and populate the stage-state contract."""
    st.markdown("<div class='stage-kicker'>01 · THE SOURCE</div>", unsafe_allow_html=True)
    st.title("Bring your story into the light")
    st.markdown(
        "<p class='stage-subtitle'>Your resume is parsed locally first. "
        "Nothing is written to disk.</p>",
        unsafe_allow_html=True,
    )
    left, center, right = st.columns([1, 2, 1])
    with center:
        with st.container(border=True):
            st.markdown("<div class='upload-glow'></div>", unsafe_allow_html=True)
            resume_file = st.file_uploader(
                "Drop your resume here",
                type=["pdf", "docx"],
                help="Text-based PDFs and DOCX files up to 10 MB are supported.",
                key="stage_resume_upload",
            )
            target_role = st.text_area(
                "Target role or job description (optional)",
                key="stage_target_role",
                height=120,
                placeholder="Paste a job description for a focused keyword audit.",
            )
            if resume_file and resume_file.size > MAX_UPLOAD_BYTES:
                st.error("Please upload a resume smaller than 10 MB.")
            can_parse = bool(
                resume_file
                and resume_file.size
                and resume_file.size <= MAX_UPLOAD_BYTES
            )
            if st.button(
                "Parse resume",
                type="primary",
                use_container_width=True,
                disabled=not can_parse,
            ):
                progress = st.progress(0, text="Preparing the parser…")
                try:
                    with st.spinner("Parsing your story..."):
                        progress.progress(15, text="Reading the document")
                        time.sleep(0.35)
                        content = resume_file.getvalue()
                        pages = extract_resume(resume_file.name, content)
                        progress.progress(55, text="Extracting resume evidence")
                        time.sleep(0.35)
                        resume_data = build_resume_data(
                            resume_file.name,
                            pages,
                            target_role,
                        )
                        progress.progress(85, text="Preparing your reveal")
                        time.sleep(0.35)
                        st.session_state["resume_data"] = resume_data
                        st.session_state["resume_bytes"] = content
                        st.session_state["resume_filename"] = resume_file.name
                        st.session_state["resume_rag"] = None
                        st.session_state.pop("chats", None)
                        st.session_state.pop("active_chat_id", None)
                        st.session_state.pop("chat_selector", None)
                        st.session_state.pop("questions", None)
                        st.session_state.pop("answers", None)
                        st.session_state["q_index"] = 0
                        st.session_state["last_feedback"] = None
                        st.session_state["celebrated"] = False
                        initialize_chats()
                        progress.progress(100, text="Your resume is ready")
                        time.sleep(0.25)
                    st.session_state.stage = "reveal"
                    st.rerun()
                except ValueError as exc:
                    progress.empty()
                    st.error(str(exc))
                except RuntimeError as exc:
                    progress.empty()
                    st.error(str(exc))

    st.button(
        "← Back to intro",
        on_click=set_stage,
        args=("intro",),
        key="upload_back",
    )
