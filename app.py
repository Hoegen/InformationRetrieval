from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

ASSISTANT_AVATAR = "🔮"

load_dotenv()

# ── Page config (must be first Streamlit call) ────────────────────────────
st.set_page_config(
    page_title="Current 93 — Lyric Oracle",
    page_icon="☽",
    layout="wide",
    initial_sidebar_state="expanded",
)

from src.retrieval import (
    LyricsIndex,
    stream_agent
)

from src.ui_components import (  # noqa: E402
    inject_theme,
    render_startup_check,
    render_citations_panel,
    render_no_evidence,
)

# ── Theme ─────────────────────────────────────────────────────────────────
inject_theme()


# ── Index (cached singleton — loaded once per process) ───────────────────
@st.cache_resource(show_spinner="Consecrating the index…")
def load_index() -> LyricsIndex:
    idx = LyricsIndex()
    idx.load()
    return idx


# ── Session state defaults ────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []

if "citations" not in st.session_state:
    st.session_state.citations = []

if "had_evidence" not in st.session_state:
    st.session_state.had_evidence = True

# ── Startup checks ────────────────────────────────────────────────────────
def _run_startup_checks() -> bool:
    """Returns True if all required conditions are met to run the app."""
    api_ok = LyricsIndex.api_key_set()
    corpus_ok = LyricsIndex.corpus_file_exists()
    cache_ok = LyricsIndex.vector_cache_exists()

    all_ok = api_ok and corpus_ok and cache_ok

    if not all_ok:
        with st.expander("⚠ Startup diagnostics", expanded=True):
            render_startup_check("OpenAI API key", api_ok,
                                 detail="" if api_ok else "Set OPENAI_API_KEY in your .env")
            render_startup_check("Lyrics corpus (current93_lyrics.jsonl)", corpus_ok,
                                 detail="" if corpus_ok else "Run current93.py to fetch lyrics")
            render_startup_check(
                "Vector cache (current93_vectors.npz)", cache_ok,
                warn=not cache_ok,
                detail="" if cache_ok else
                "Run the vectorization cell in 'Current 93 permanent.ipynb'",
            )
    return all_ok


# ── Sidebar ───────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ☽ Sources")
    st.markdown(
        '<hr style="border-color:#2a1a2a;"/>',
        unsafe_allow_html=True,
    )
    render_citations_panel(st.session_state.citations)

    st.markdown('<hr style="border-color:#2a1a2a;"/>', unsafe_allow_html=True)
    if st.button("Clear history", use_container_width=True):
        st.session_state.history = []
        st.session_state.citations = []
        st.session_state.had_evidence = True
        st.rerun()

    st.markdown(
        '<p style="color:#3a2a2a;font-size:0.72em;margin-top:2rem;">'
        "Corpus: Current 93 lyrics only · v1</p>",
        unsafe_allow_html=True,
    )

# ── Main area ─────────────────────────────────────────────────────────────
st.markdown("# Current 93 — Lyric Oracle")
st.markdown(
    '<p style="color:#5a4a3a;font-size:0.88em;">'
    "Ask about themes, imagery, symbols, or specific lines from the Current 93 catalogue."
    "</p>",
    unsafe_allow_html=True,
)

if not _run_startup_checks():
    st.stop()

index = load_index()

# Render existing conversation history
for msg in st.session_state.history:
    avatar = ASSISTANT_AVATAR if msg["role"] == "assistant" else None
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# Chat input
if prompt := st.chat_input("Ask about the songs…"):
    # Display user message immediately
    with st.chat_message("user"):
        st.markdown(prompt)

    # Retrieval
    stream, stream_state = stream_agent(
    query=prompt,
    history=st.session_state.history,
    index=index,
    )

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        response_text = st.write_stream(stream)

    st.session_state.citations = stream_state["citations"]
    st.session_state.had_evidence = stream_state["had_evidence"]
    
    if stream_state.get("used_retrieval") and not stream_state["had_evidence"]:
        render_no_evidence()
    
    st.session_state.history.append({"role": "user", "content": prompt})
    st.session_state.history.append({"role": "assistant", "content": str(response_text)})

    # Refresh sidebar with new citations
    st.rerun()