"""Tantrik AI's staged, resume-grounded interview practice experience."""

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = str(Path(__file__).resolve().parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ui.stages.intro import render_intro
from ui.stages.quiz import render_quiz
from ui.stages.result import render_result
from ui.stages.reveal import render_reveal
from ui.stages.upload import render_upload


def inject_css() -> None:
    """Inject shared responsive styling once at the top of each Streamlit run."""
    st.markdown(
        """
        <style>
        :root {
            --ink: #342b30; --muted: #766b70; --paper: #fbf8f4;
            --rose: #a55358; --rose-dark: #87434a; --blush: #f2e4df;
            --sage: #667966; --sand: #d8c5a5;
        }
        .stApp {
            background:
              radial-gradient(ellipse at 4% 0%, rgba(225, 194, 187, .26), transparent 31%),
              radial-gradient(ellipse at 96% 74%, rgba(194, 207, 190, .19), transparent 33%),
              #f5f0e9;
            color: var(--ink);
        }
        [data-testid="stHeader"] { background: #f5f0e9; }
        [data-testid="stAppViewContainer"] .main .block-container {
            max-width: 1180px; padding: 2rem clamp(1rem, 4vw, 3rem) 4rem;
        }
        [data-testid="stSidebar"] {
            background: #fffdfa; border-right: 1px solid #e8ddd7;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] label { color: var(--ink) !important; }
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: var(--muted); }
        h1, h2, h3 { color: var(--ink); font-family: Georgia, "Times New Roman", serif; }
        p, li, label, .stCaption { color: #655b60; }
        .stage-kicker {
            margin: .4rem 0 .4rem; color: var(--rose); font-size: .73rem;
            font-weight: 800; letter-spacing: .22em; text-transform: uppercase;
        }
        .stage-subtitle { color: #756a6e; font-size: 1.05rem; line-height: 1.65; }
        .intro-cta-caption { text-align: center; color: #766b70; margin: .6rem 0 1rem; }
        div.stButton > button, [data-testid="stDownloadButton"] button {
            min-height: 2.7rem; border-radius: 12px; font-weight: 700;
            color: #44373a !important; background: #f1e5df !important;
            border: 1px solid #dfc9c1 !important; box-shadow: none !important;
            transition: background .18s ease, transform .18s ease, border-color .18s ease;
        }
        div.stButton > button *,
        [data-testid="stDownloadButton"] button * { color: #44373a !important; }
        div.stButton > button[kind="primary"] {
            color: #fffaf7 !important; background: var(--rose) !important;
            border-color: var(--rose) !important;
        }
        div.stButton > button[kind="primary"] * { color: #fffaf7 !important; }
        div.stButton > button:hover,
        [data-testid="stDownloadButton"] button:hover {
            transform: translateY(-1px); background: #ead7d0 !important;
            border-color: #c9a9a0 !important; color: #342b30 !important;
        }
        div.stButton > button[kind="primary"]:hover {
            background: var(--rose-dark) !important; border-color: var(--rose-dark) !important;
            color: #fffaf7 !important;
        }
        div.stButton > button:focus-visible,
        [data-testid="stDownloadButton"] button:focus-visible {
            outline: 3px solid #c28079 !important; outline-offset: 2px;
        }
        div.stButton > button:disabled { opacity: .58; color: #74676b !important; }
        [data-testid="stFileUploaderDropzone"] {
            min-height: 150px; background: #fffdfa;
            border: 1px dashed #bf8e87; border-radius: 18px;
            box-shadow: inset 0 0 28px rgba(181, 128, 117, .07);
        }
        [data-testid="stFileUploaderDropzone"] * { color: #53464a !important; }
        [data-testid="stTextArea"] textarea,
        [data-testid="stTextInput"] input {
            color: #342b30 !important; background: #fffdfa !important;
            border: 1px solid #dfd1ca; border-radius: 12px;
        }
        [data-testid="stSelectbox"] [role="combobox"] {
            color: #342b30; background: #fffdfa;
        }
        [data-testid="stMetric"] {
            color: var(--ink); background: #fffdfa; border: 1px solid #e8ddd7;
            border-radius: 15px; padding: 1rem; box-shadow: 0 5px 18px rgba(68, 47, 42, .04);
        }
        [data-testid="stMetricValue"] { color: var(--rose); }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(255, 253, 250, .88);
            border-color: #e8ddd7 !important; border-radius: 18px;
            box-shadow: 0 7px 22px rgba(68, 47, 42, .035);
        }
        .reveal-card { min-height: 285px; animation: cardIn .65s ease-out both; }
        .card-one { animation-delay: .08s; } .card-two { animation-delay: .24s; }
        .card-three { animation-delay: .4s; }
        .reveal-card h3 { margin: .35rem 0 1rem; }
        .card-eyebrow { color: var(--rose); font-size: .65rem; letter-spacing: .17em; font-weight: 800; }
        .chip-row { display: flex; flex-wrap: wrap; gap: .45rem; margin: .6rem 0; }
        .chip {
            display: inline-flex; border-radius: 999px; padding: .35rem .65rem;
            font-size: .76rem; border: 1px solid rgba(80,60,62,.13);
        }
        .chip-technical { color: #59446c; background: #eee6f4; }
        .chip-ai { color: #345b54; background: #e3eee8; }
        .chip-data { color: #38536b; background: #e4edf3; }
        .chip-people { color: #725334; background: #f4ead9; }
        .timeline { padding-left: 1.2rem; }
        .timeline li { padding: 0 0 .95rem .3rem; color: #443a3d; }
        .timeline li::marker { color: var(--rose); }
        .timeline-meta { display: block; color: #8a625f; font-size: .78rem; margin: .2rem 0; }
        .timeline p, .activity-list { color: #655b60; font-size: .87rem; line-height: 1.5; }
        .activity-list { padding-left: 1.1rem; }
        .muted { color: var(--muted); font-size: .83rem; }
        .summary-card {
            position: relative; overflow: hidden; border-radius: 16px; padding: .5rem 1rem;
            background: linear-gradient(#fffdfa, #fffdfa) padding-box,
              linear-gradient(110deg, #e8ddd7, #d7aaa2, #c8d3c4, #e8ddd7) border-box;
            border: 1px solid transparent; background-size: 100% 100%, 240% 100%;
            animation: shimmer 12s linear infinite;
        }
        [data-testid="stChatMessage"] {
            background: #fffdfa; border: 1px solid #eadfd9; border-radius: 16px;
        }
        [data-testid="stChatInput"] textarea {
            color: #342b30 !important; background: #fffdfa !important;
            border: 1px solid #cfaaa1;
        }
        [data-testid="stProgress"] > div > div > div { background: var(--rose); }
        @keyframes cardIn { from { opacity: 0; transform: translateY(18px); }
          to { opacity: 1; transform: translateY(0); } }
        @keyframes shimmer { to { background-position: 0 0, 240% 0; } }
        @media (max-width: 680px) {
            [data-testid="stAppViewContainer"] .main .block-container { padding: 1rem .75rem 3rem; }
            .stage-subtitle { font-size: .96rem; }
            .reveal-card { min-height: 0; }
        }
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after { animation-duration: .01ms !important; animation-iteration-count: 1 !important; scroll-behavior: auto !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialize_state() -> None:
    """Initialize the state-machine data contract without overwriting user work."""
    defaults = {
        "stage": "intro",
        "resume_data": None,
        "resume_bytes": None,
        "resume_filename": None,
        "resume_rag": None,
        "chats": {},
        "questions": [],
        "q_index": 0,
        "answers": [],
        "last_feedback": None,
        "celebrated": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def main() -> None:
    st.set_page_config(layout="wide", page_icon="🔮", page_title="Tantrik AI")
    inject_css()
    initialize_state()

    stage_renderers = {
        "intro": render_intro,
        "upload": render_upload,
        "reveal": render_reveal,
        "quiz": render_quiz,
        "result": render_result,
    }
    renderer = stage_renderers.get(st.session_state.stage)
    if renderer is None:
        st.session_state.stage = "intro"
        st.rerun()
        return

    stage_placeholder = st.empty()
    with stage_placeholder.container():
        renderer()


if __name__ == "__main__":
    main()
