"""Session-scoped chat creation, selection, renaming, and deletion."""

import uuid

import streamlit as st


def new_chat() -> str:
    chat_id = uuid.uuid4().hex[:10]
    st.session_state.setdefault("chats", {})[chat_id] = {
        "title": "New chat",
        "messages": [],
    }
    st.session_state["active_chat_id"] = chat_id
    st.session_state["chat_selector"] = chat_id
    return chat_id


def delete_chat(chat_id: str) -> None:
    chats = st.session_state["chats"]
    chats.pop(chat_id, None)
    if not chats:
        new_chat()
        return
    active_id = next(iter(chats))
    st.session_state["active_chat_id"] = active_id
    st.session_state["chat_selector"] = active_id


def initialize_chats() -> None:
    chats = st.session_state.get("chats")
    if not chats:
        chats = {}
        previous_messages = st.session_state.pop("chat_history", [])
        chat_id = uuid.uuid4().hex[:10]
        chats[chat_id] = {
            "title": "Resume chat",
            "messages": previous_messages,
        }
        st.session_state["chats"] = chats
        st.session_state["active_chat_id"] = chat_id
        st.session_state["chat_selector"] = chat_id
    elif st.session_state.get("active_chat_id") not in chats:
        active_id = next(iter(chats))
        st.session_state["active_chat_id"] = active_id
        st.session_state["chat_selector"] = active_id


def render_chat_manager() -> None:
    initialize_chats()
    chats = st.session_state["chats"]
    st.markdown("### 💬 Your chats")
    if st.button("＋ New chat", key="new_chat_button", use_container_width=True):
        new_chat()
        st.rerun()

    active_id = st.session_state["active_chat_id"]
    chat_ids = list(chats)
    selected_id = st.selectbox(
        "Conversation",
        options=chat_ids,
        index=chat_ids.index(active_id),
        format_func=lambda chat_id: chats[chat_id]["title"],
        key="chat_selector",
        label_visibility="collapsed",
    )
    st.session_state["active_chat_id"] = selected_id
    st.caption(f"{len(chats[selected_id]['messages'])} messages in this chat")

    with st.expander("Rename or delete"):
        with st.form(key=f"manage_chat_form_{selected_id}"):
            title = st.text_input(
                "Chat name",
                value=chats[selected_id]["title"],
                max_chars=50,
                key=f"chat_title_{selected_id}",
            )
            rename = st.form_submit_button("Save name", use_container_width=True)
        if rename:
            if title.strip():
                chats[selected_id]["title"] = title.strip()
            st.rerun()
        st.button(
            "Delete this chat",
            key=f"delete_chat_{selected_id}",
            on_click=delete_chat,
            args=(selected_id,),
        )
