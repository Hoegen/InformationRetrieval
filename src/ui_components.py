from __future__ import annotations

import streamlit as st

from src.retrieval import Citation

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

_CSS = """
<style>
/* ── Global reset ───────────────────────────────────────────── */
html, body, [data-testid="stAppViewContainer"] {
    background-color: #0d0b0e !important;
}

[data-testid="stAppViewContainer"] > .main {
    background-color: #0d0b0e;
}

/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stToolbar"] { display: none; }

/* ── Typography ─────────────────────────────────────────────── */
html { font-family: 'Palatino Linotype', 'Palatino', 'Book Antiqua', Georgia, serif; }

h1 {
    color: #d4c5a9;
    letter-spacing: 0.08em;
    font-size: 1.7rem;
    font-weight: normal;
    border-bottom: 1px solid #3a1a1a;
    padding-bottom: 0.4rem;
    margin-bottom: 0.2rem;
}

h2, h3 {
    color: #b5962a;
    letter-spacing: 0.05em;
    font-weight: normal;
}

p, li, [data-testid="stMarkdownContainer"] {
    color: #d4c5a9;
    line-height: 1.75;
}

/* ── Sidebar ────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background-color: #100d14 !important;
    border-right: 1px solid #2a1a2a;
}

[data-testid="stSidebar"] * {
    color: #c8b89a !important;
}

/* ── Chat messages ──────────────────────────────────────────── */
[data-testid="stChatMessage"] {
    background: transparent !important;
    border: none !important;
}

/* User bubble */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background: #1a1520 !important;
    border-left: 3px solid #6b1a1a !important;
    border-radius: 0 6px 6px 0 !important;
    padding: 0.5rem 0.75rem !important;
    margin: 0.4rem 0 !important;
}

/* Assistant bubble */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
    background: #110f14 !important;
    border-left: 3px solid #b5962a !important;
    border-radius: 0 6px 6px 0 !important;
    padding: 0.5rem 0.75rem !important;
    margin: 0.4rem 0 !important;
}

/* Avatar icons */
[data-testid="chatAvatarIcon-user"] svg { fill: #6b1a1a !important; }
[data-testid="chatAvatarIcon-assistant"] svg { fill: #b5962a !important; }

/* ── Chat input ─────────────────────────────────────────────── */
[data-testid="stChatInput"] {
    background-color: #1a1520 !important;
    border-top: 1px solid #2a1a2a;
}

[data-testid="stChatInput"] textarea {
    background-color: #1a1520 !important;
    color: #d4c5a9 !important;
    caret-color: #b5962a;
}

/* ── Buttons ────────────────────────────────────────────────── */
.stButton > button {
    background: #1a0a0a;
    color: #b5962a;
    border: 1px solid #6b1a1a;
    border-radius: 3px;
    font-family: inherit;
    letter-spacing: 0.05em;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    background: #2a1010;
    border-color: #b5962a;
    color: #d4c5a9;
}

/* ── Status banners ─────────────────────────────────────────── */
.startup-ok {
    background: #0d1a0d;
    border-left: 4px solid #2a6b2a;
    color: #7ab87a;
    padding: 8px 14px;
    margin: 4px 0;
    border-radius: 0 4px 4px 0;
    font-size: 0.85em;
}

.startup-warn {
    background: #1a1400;
    border-left: 4px solid #8b6a00;
    color: #c8a020;
    padding: 8px 14px;
    margin: 4px 0;
    border-radius: 0 4px 4px 0;
    font-size: 0.85em;
}

.startup-error {
    background: #1a0808;
    border-left: 4px solid #8b1a1a;
    color: #cc5555;
    padding: 8px 14px;
    margin: 4px 0;
    border-radius: 0 4px 4px 0;
    font-size: 0.85em;
}

/* ── Citation cards ─────────────────────────────────────────── */
.citation-card {
    background: #16121e;
    border: 1px solid #3d2b4a;
    border-top: 2px solid #6b1a1a;
    padding: 12px 14px;
    margin: 8px 0;
    border-radius: 4px;
}

.citation-title {
    color: #b5962a;
    font-weight: bold;
    font-size: 0.95em;
    letter-spacing: 0.03em;
}

.citation-meta {
    color: #7a6d5e;
    font-size: 0.78em;
    margin-top: 2px;
}

.citation-verse {
    color: #a09080;
    font-style: italic;
    font-size: 0.82em;
    border-left: 2px solid #3d2b4a;
    padding-left: 8px;
    margin-top: 8px;
    white-space: pre-wrap;
}

/* ── Dividers ───────────────────────────────────────────────── */
hr {
    border: none;
    border-top: 1px solid #2a1a2a;
    margin: 1rem 0;
}

/* ── Scrollbar ──────────────────────────────────────────────── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0d0b0e; }
::-webkit-scrollbar-thumb { background: #3a1a1a; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #6b1a1a; }
</style>
"""


def inject_theme() -> None:
    """Inject global CSS. Call once at app startup."""
    st.markdown(_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Startup check rendering
# ---------------------------------------------------------------------------

def render_startup_check(label: str, ok: bool, warn: bool = False, detail: str = "") -> None:
    if ok:
        cls, icon = "startup-ok", "✓"
    elif warn:
        cls, icon = "startup-warn", "⚠"
    else:
        cls, icon = "startup-error", "✗"

    extra = f" — {detail}" if detail else ""
    st.markdown(
        f'<div class="{cls}">{icon} {label}{extra}</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Citation rendering
# ---------------------------------------------------------------------------

def render_citation_card(citation: Citation, index: int) -> None:
    meta_parts = []
    if citation.album:
        meta_parts.append(citation.album)
    if citation.year:
        meta_parts.append(str(citation.year))
    meta_str = " · ".join(meta_parts) if meta_parts else "—"

    url_html = (
        f'<a href="{citation.url}" target="_blank" '
        f'style="color:#7a4a4a;font-size:0.75em;text-decoration:none;">↗ Genius</a>'
        if citation.url
        else ""
    )

    verses_html = "".join(
        f'<div class="citation-verse">{v}</div>'
        for v in citation.matched_verses[:3]  # cap at 3 matched verses
    )

    st.markdown(
        f"""
        <div class="citation-card">
            <div class="citation-title">{index}. {citation.title} {url_html}</div>
            <div class="citation-meta">{meta_str}</div>
            {verses_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_citations_panel(citations: list[Citation]) -> None:
    if not citations:
        st.markdown(
            '<p style="color:#5a4a3a;font-size:0.85em;font-style:italic;">'
            "No citations for this answer.</p>",
            unsafe_allow_html=True,
        )
        return

    for i, citation in enumerate(citations, start=1):
        render_citation_card(citation, i)


# ---------------------------------------------------------------------------
# No-evidence message
# ---------------------------------------------------------------------------

def render_no_evidence() -> None:
    st.markdown(
        '<div class="startup-warn">'
        "No sufficiently relevant lyrics were found for this question. "
        "The answer cannot be grounded in the corpus."
        "</div>",
        unsafe_allow_html=True,
    )