"""Streamlit interface for private, resume-grounded recall practice."""

import hashlib
import html
import sys
from pathlib import Path

import streamlit as st

# Streamlit may put only the script directory on sys.path when launched by file path.
project_root = str(Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from genai.RAG_pipeline import ResumeRAG
from genai.config import config
from genai.llm_client import LLMConfigurationError, LLMServiceError
from genai.skill_gap import analyze_keywords, improvement_suggestions
from ui.chat_manager import initialize_chats as _initialize_chats
from ui.chat_manager import render_chat_manager as _render_chat_manager


MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def _render_styles() -> None:
    st.markdown(
        """
        <style>
        .stApp { background: #f5f7fb; }
        [data-testid="stHeader"] { background: rgba(245, 247, 251, .92); }
        [data-testid="stAppViewContainer"] .main .block-container {
            max-width: 1180px; padding-top: 2rem; padding-bottom: 4rem;
        }
        [data-testid="stSidebar"] {
            background: #101827; border-right: 1px solid #263449;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] label { color: #e8eef8; }
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #aab8ca; }
        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
            background: #182337; border: 1px dashed #536782;
        }
        [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] * {
            color: #e8eef8;
        }
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] textarea { color: #17263b; }
        [data-testid="stSidebar"] button[kind="secondary"] {
            color: #e8eef8; background: #1b2b40; border: 1px solid #344864;
        }
        [data-testid="stTabs"] button[role="tab"] {
            font-weight: 650; padding: .8rem 1rem;
        }
        [data-testid="stMetric"] {
            background: white; border: 1px solid #e5eaf2; border-radius: 14px;
            padding: 1rem 1.1rem; box-shadow: 0 4px 16px rgba(20, 36, 61, .04);
        }
        .rr-hero {
            position: relative; overflow: hidden; border-radius: 24px;
            padding: 2.2rem 2.4rem; margin-bottom: 1.25rem;
            color: #f8fbff; background: linear-gradient(120deg, #10243d, #173b58 62%, #176b70);
            box-shadow: 0 16px 38px rgba(16, 36, 61, .16);
        }
        .rr-hero:after {
            content: ""; position: absolute; width: 280px; height: 280px; right: -80px;
            top: -150px; border: 1px solid rgba(255,255,255,.16); border-radius: 50%;
            box-shadow: 0 0 0 32px rgba(255,255,255,.035), 0 0 0 68px rgba(255,255,255,.025);
        }
        .rr-kicker {
            color: #83e0d0; font-size: .75rem; font-weight: 800;
            letter-spacing: .16em; text-transform: uppercase; margin-bottom: .8rem;
        }
        .rr-hero h1 {
            color: white; font-size: clamp(2rem, 4.5vw, 3.2rem);
            letter-spacing: -.045em; line-height: 1.08; margin: 0 0 .8rem;
        }
        .rr-hero p { color: #d3e2ed; font-size: 1.05rem; max-width: 720px; margin: 0; }
        .rr-chip {
            display: inline-block; margin-top: 1.15rem; padding: .4rem .7rem;
            border: 1px solid rgba(255,255,255,.2); border-radius: 999px;
            color: #e8f4f4; font-size: .78rem;
        }
        .rr-card {
            height: 100%; min-height: 168px; background: white;
            border: 1px solid #e5eaf2; border-radius: 17px; padding: 1.2rem;
            box-shadow: 0 5px 18px rgba(20, 36, 61, .045);
        }
        .rr-card-icon { font-size: 1.5rem; margin-bottom: .55rem; }
        .rr-card h3 { color: #17263b; font-size: 1.04rem; margin: 0 0 .4rem; }
        .rr-card p { color: #637287; font-size: .91rem; line-height: 1.5; margin: 0; }
        .rr-section {
            color: #15243a; font-size: 1.35rem; font-weight: 750;
            letter-spacing: -.025em; margin: 1.4rem 0 .3rem;
        }
        .rr-subtitle { color: #66758a; margin: 0 0 1rem; }
        .rr-step {
            background: white; border: 1px solid #e5eaf2; border-radius: 14px;
            padding: 1rem 1.1rem; min-height: 105px;
        }
        .rr-step b { color: #15756e; font-size: .77rem; letter-spacing: .1em; }
        .rr-step strong { display: block; color: #17263b; margin: .35rem 0 .2rem; }
        .rr-step span { color: #66758a; font-size: .86rem; }
        .rr-privacy {
            border-left: 4px solid #1c9a89; border-radius: 8px; padding: .85rem 1rem;
            background: #e9f7f4; color: #315b59; font-size: .9rem; margin: 1.1rem 0;
        }
        .rr-status {
            display: inline-block; padding: .32rem .62rem; border-radius: 999px;
            background: #e9f7f4; color: #176f65; font-size: .78rem; font-weight: 700;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_hero(indexed_name: str | None = None) -> None:
    title = "Your resume, ready for recall." if indexed_name else "Know your resume by heart."
    subtitle = (
        f"Your private practice space is ready for {html.escape(indexed_name)}. "
        "Explore your evidence, rehearse your stories, and ask grounded questions."
        if indexed_name
        else "Turn your resume into a personal interview coach. Practice your stories, "
        "find weak evidence, and prepare with answers grounded in your own experience."
    )
    st.markdown(
        f"""
        <section class="rr-hero">
          <div class="rr-kicker">Resume Recall Coach · Your career, clearly told</div>
          <h1>{html.escape(title)}</h1>
          <p>{subtitle}</p>
          <span class="rr-chip">Private session · Resume-grounded · Built for practice</span>
        </section>
        """,
        unsafe_allow_html=True,
    )


def _render_landing() -> None:
    _render_hero()
    st.markdown('<div class="rr-section">A better way to prepare</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="rr-subtitle">Everything you need to remember your experience and speak about it with confidence.</p>',
        unsafe_allow_html=True,
    )
    columns = st.columns(3)
    cards = (
        (
            "🧠",
            "Practice active recall",
            "Answer questions about your projects and achievements before revealing a resume-grounded answer.",
        ),
        (
            "🔎",
            "See your evidence",
            "Compare your resume with a target role. Find keywords that are missing, mentioned once, or supported repeatedly.",
        ),
        (
            "💬",
            "Ask your resume",
            "Ask about skills, timelines, and results. Answers retrieve relevant excerpts instead of guessing.",
        ),
    )
    for column, (icon, title, description) in zip(columns, cards):
        with column:
            st.markdown(
                f"""
                <article class="rr-card">
                  <div class="rr-card-icon">{icon}</div>
                  <h3>{title}</h3>
                  <p>{description}</p>
                </article>
                """,
                unsafe_allow_html=True,
            )

    st.markdown('<div class="rr-section">Get started in three steps</div>', unsafe_allow_html=True)
    steps = st.columns(3)
    for column, number, title, description in zip(
        steps,
        ("STEP 01", "STEP 02", "STEP 03"),
        ("Upload your resume", "Add a target role", "Start practicing"),
        (
            "Use the upload panel in the left sidebar.",
            "Optional: paste a job description for a focused keyword check.",
            "Select Parse resume, then start a chat or open a practice tab.",
        ),
    ):
        with column:
            st.markdown(
                f'<div class="rr-step"><b>{number}</b><strong>{title}</strong>'
                f"<span>{description}</span></div>",
                unsafe_allow_html=True,
            )
    st.markdown(
        '<div class="rr-privacy"><strong>Your privacy matters.</strong> '
        "Your resume index stays in this browser session and is not saved to disk. "
        "Retrieved excerpts are sent to your selected AI provider only when you use an AI feature.</div>",
        unsafe_allow_html=True,
    )
    st.caption(
        f"AI provider: {config.llm_provider} · model: {config.llm_model}. "
        "Keyword checks and basic writing suggestions work without an AI key."
    )


def _show_llm_error(error: Exception) -> None:
    st.error(str(error))
    with st.expander("Groq / OpenAI setup help"):
        st.markdown(
            "1. Copy `.env.example` to `.env` in the project root.\n"
            "2. For Groq, set `LLM_PROVIDER=groq` and add your key as "
            "`GROQ_API_KEY=your_key_here`.\n"
            "3. If Groq is unavailable, set `LLM_PROVIDER=openai`, add "
            "`OPENAI_API_KEY=your_key_here`, and set `LLM_MODEL=gpt-4o-mini`.\n"
            "4. Restart Streamlit after changing `.env`. Never paste API keys into "
            "the resume, chat, source code, or a public repository."
        )


def _reset_practice() -> None:
    st.session_state.pop("quiz", None)
    st.session_state["quiz_index"] = 0
    st.session_state["quiz_revealed"] = False
    for key in list(st.session_state.keys()):
        if key.startswith("quiz_answer_"):
            del st.session_state[key]


def main() -> None:
    st.set_page_config(page_title="Resume Recall Coach", page_icon="🧠", layout="wide")
    _render_styles()

    with st.sidebar:
        st.markdown("## 🧠 Resume coach")
        st.caption("Upload once. Practice with purpose.")
        st.markdown("### 1 · Your resume")
        upload = st.file_uploader(
            "Upload a text-based PDF, TXT, or Markdown resume",
            type=["pdf", "txt", "md"],
        )
        st.markdown("### 2 · Your target role")
        job_description = st.text_area(
            "Target job description (optional)",
            height=180,
            help="Paste a target description to check which of its listed skills have clear evidence in your resume.",
        )
        file_bytes = upload.getvalue() if upload else b""
        file_hash = hashlib.sha256(file_bytes).hexdigest() if file_bytes else ""
        if len(file_bytes) > MAX_UPLOAD_BYTES:
            st.error("Please upload a resume smaller than 10 MB.")
        can_index = bool(upload and file_bytes and len(file_bytes) <= MAX_UPLOAD_BYTES)
        if st.button("Parse resume", type="primary", disabled=not can_index):
            try:
                with st.spinner("Extracting text and building a private semantic index…"):
                    st.session_state["resume_rag"] = ResumeRAG(upload.name, file_bytes)
                    st.session_state["resume_hash"] = file_hash
                    st.session_state["resume_name"] = upload.name
                    st.session_state.pop("chats", None)
                    st.session_state.pop("active_chat_id", None)
                    st.session_state.pop("chat_selector", None)
                    _initialize_chats()
                    _reset_practice()
                    st.session_state.pop("resume_feedback", None)
            except (ValueError, RuntimeError) as exc:
                st.error(str(exc))

        if st.session_state.get("resume_rag"):
            _render_chat_manager()

        provider_keys = {
            "groq": config.groq_api_key,
            "openai": config.openai_api_key,
        }
        provider_ready = bool(provider_keys.get(config.llm_provider))
        st.markdown("### 3 · Your AI coach")
        st.caption(f"Provider: `{config.llm_provider}` · model: `{config.llm_model}`")
        if provider_ready:
            st.success("AI features are configured")
        else:
            st.warning("Add an API key in `.env` to enable AI coaching")
        with st.expander("Provider setup"):
            st.markdown(
                "Set `GROQ_API_KEY` for Groq or set `LLM_PROVIDER=openai` and "
                "`OPENAI_API_KEY` for OpenAI in the project `.env` file. "
                "Restart Streamlit after editing it."
            )
        if st.session_state.get("resume_name"):
            st.caption(f"Indexed: {st.session_state['resume_name']}")
        if st.button("Clear session", use_container_width=True):
            for key in (
                "resume_rag",
                "resume_hash",
                "resume_name",
                "chat_history",
                "chats",
                "active_chat_id",
                "chat_selector",
                "resume_feedback",
            ):
                st.session_state.pop(key, None)
            _reset_practice()
            st.rerun()

    rag = st.session_state.get("resume_rag")
    indexed_hash = st.session_state.get("resume_hash")
    if not rag:
        _render_landing()
        return
    if upload and file_hash != indexed_hash:
        _render_hero(st.session_state.get("resume_name"))
        st.warning("You selected a different file. Select **Parse resume** to re-index it.")
        return

    _render_hero(st.session_state.get("resume_name"))
    st.markdown(
        '<div class="rr-privacy"><strong>Session only.</strong> Your resume text and '
        "semantic index are kept in this session and are cleared when you clear the session. "
        "AI actions send retrieved excerpts to the configured provider.</div>",
        unsafe_allow_html=True,
    )
    ask_tab, insights_tab, practice_tab = st.tabs(
        ["💬 Resume chat", "📊 Role fit & improvements", "🎯 Recall practice"]
    )

    with insights_tab:
        st.markdown('<div class="rr-section">Your evidence at a glance</div>', unsafe_allow_html=True)
        st.markdown(
            '<p class="rr-subtitle">These counts describe resume wording, not your actual abilities. '
            "Only include a keyword when it reflects your real experience.</p>",
            unsafe_allow_html=True,
        )
        findings = analyze_keywords(rag.resume_text, job_description)
        if job_description.strip():
            st.subheader("Target keyword evidence")
            st.caption(
                "This checks a curated set of technical and professional terms appearing "
                "in the pasted job description. “Not found” means the resume text does "
                "not show the term; it does not mean you lack that skill."
            )
        else:
            st.subheader("Resume evidence check")
            st.caption(
                "Add a target job description in the sidebar for a role-specific keyword "
                "comparison. This general check looks for common evidence terms."
            )
        if job_description.strip() and not findings:
            st.warning(
                "No terms from the built-in keyword list were recognized in this job "
                "description. The list is not exhaustive; check the description and "
                "review its important skills manually."
            )
        repeated = sum(item.status == "Repeated" for item in findings)
        weak = sum(item.status == "Mentioned once" for item in findings)
        missing = sum(item.status == "Not found" for item in findings)
        col1, col2, col3 = st.columns(3)
        col1.metric("Repeated evidence", repeated)
        col2.metric("Mentioned once", weak)
        col3.metric("Not found", missing)
        st.dataframe(
            [
                {"Keyword": item.keyword, "Mentions": item.mentions, "Evidence": item.status}
                for item in findings
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.markdown('<div class="rr-section">Your next improvements</div>', unsafe_allow_html=True)
        for suggestion in improvement_suggestions(rag.resume_text, findings):
            st.markdown(f"- {suggestion}")
        if st.button("✨ Get personalized AI feedback", type="primary"):
            try:
                with st.spinner("Reviewing the indexed resume excerpts…"):
                    st.session_state["resume_feedback"] = rag.get_feedback(job_description)
            except (LLMConfigurationError, LLMServiceError) as exc:
                _show_llm_error(exc)
            except ValueError as exc:
                st.error(str(exc))
        if st.session_state.get("resume_feedback"):
            st.markdown("#### Coach's notes")
            st.markdown(st.session_state["resume_feedback"])

    with ask_tab:
        st.markdown('<div class="rr-section">Ask your resume</div>', unsafe_allow_html=True)
        st.markdown(
            '<p class="rr-subtitle">Ask a question about your experience. Answers use retrieved resume excerpts and remember recent turns in this chat.</p>',
            unsafe_allow_html=True,
        )
        with st.expander("Try a question"):
            st.markdown(
                "- What problem did my main project solve?\n"
                "- Which tools did I use, and why?\n"
                "- What results or impact did I describe?\n"
                "- What should I clarify before an interview?"
            )
        chats = st.session_state["chats"]
        active_chat = chats[st.session_state["active_chat_id"]]
        for message in active_chat["messages"]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
                if message.get("sources"):
                    st.caption("Retrieved from: " + " · ".join(message["sources"]))
        question = st.chat_input("Ask about a project, skill, result, or timeline")
        if question:
            if active_chat["title"] == "New chat":
                active_chat["title"] = question.strip()[:42] or "Resume chat"
            previous_messages = list(active_chat["messages"])
            active_chat["messages"].append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.markdown(question)
            with st.chat_message("assistant"):
                try:
                    with st.spinner("Searching your resume and preparing a grounded answer…"):
                        response, sources = rag.answer(question, previous_messages)
                    st.markdown(response)
                    source_labels = list(
                        dict.fromkeys(
                            f"{item.chunk.source}"
                            + (f", page {item.chunk.page}" if item.chunk.page else "")
                            for item in sources
                        )
                    )
                    st.caption("Retrieved from: " + " · ".join(source_labels))
                    active_chat["messages"].append(
                        {"role": "assistant", "content": response, "sources": source_labels}
                    )
                    st.rerun()
                except (LLMConfigurationError, LLMServiceError) as exc:
                    _show_llm_error(exc)
                except ValueError as exc:
                    st.error(str(exc))

    with practice_tab:
        st.markdown('<div class="rr-section">Recall practice</div>', unsafe_allow_html=True)
        st.markdown(
            '<p class="rr-subtitle">Say it from memory first. Reveal the suggested answer only after you have tried.</p>',
            unsafe_allow_html=True,
        )
        st.write(
            "Practice project stories, responsibilities, skills, and outcomes drawn from your resume."
        )
        question_count = st.slider("Questions", min_value=3, max_value=8, value=5)
        if st.button("Generate practice questions"):
            try:
                with st.spinner("Creating questions from your resume…"):
                    st.session_state["quiz"] = rag.generate_quiz(question_count)
                    st.session_state["quiz_index"] = 0
                    st.session_state["quiz_revealed"] = False
            except (LLMConfigurationError, LLMServiceError) as exc:
                _show_llm_error(exc)
            except ValueError as exc:
                st.error(str(exc))
        quiz = st.session_state.get("quiz", [])
        index = st.session_state.get("quiz_index", 0)
        if quiz and index < len(quiz):
            item = quiz[index]
            st.progress((index + 1) / len(quiz), text=f"Question {index + 1} of {len(quiz)}")
            st.markdown(f"**{item['question']}**")
            st.text_area(
                "Your answer (optional)",
                key=f"quiz_answer_{index}",
                placeholder="Say your answer out loud or jot down the key points…",
            )
            if not st.session_state.get("quiz_revealed", False):
                if st.button("Reveal a grounded answer"):
                    st.session_state["quiz_revealed"] = True
                    st.rerun()
            else:
                st.markdown("**Suggested answer**")
                st.info(item["answer"])
                if item.get("source"):
                    st.caption(f"Resume source: {item['source']}")
                if st.button(
                    "Next question" if index + 1 < len(quiz) else "Finish practice"
                ):
                    st.session_state["quiz_index"] = index + 1
                    st.session_state["quiz_revealed"] = False
                    st.rerun()
        elif quiz:
            st.success("Practice complete. Repeat any story that felt difficult to recall.")
            if st.button("Start this practice set again"):
                st.session_state["quiz_index"] = 0
                st.session_state["quiz_revealed"] = False
                st.rerun()


if __name__ == "__main__":
    main()