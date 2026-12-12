"""Stage navigation callbacks shared by the wizard pages."""

import streamlit as st


def set_stage(stage: str) -> None:
    st.session_state.stage = stage


def reset_to_home() -> None:
    for key in list(st.session_state.keys()):
        if key != "stage":
            st.session_state.pop(key, None)
    st.session_state.stage = "intro"
