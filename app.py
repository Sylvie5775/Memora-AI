"""MEMORA AI - Dark Academia Personal Knowledge & Document Assistant."""

from __future__ import annotations

import base64
import html
import os
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from ai_engine import (
    answer_question,
    compute_archive_analytics,
    generate_flashcards,
    generate_quiz,
    generate_study_roadmap,
    highlight_keywords,
    summarize_content,
    test_api_connection,
)
from db import (
    add_document,
    add_note,
    delete_document,
    delete_note,
    get_all_knowledge_items,
    get_all_tags,
    get_documents,
    get_notes,
    init_db,
    toggle_pin_note,
    update_note,
)
from pdf_utils import extract_text_from_pdf

st.set_page_config(
    page_title="MEMORA AI — Scholarly Archive",
    page_icon="🕯️",
    layout="wide",
)

def _load_dotenv() -> None:
    """Load key=value pairs from a local .env file into os.environ if not already set."""
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and val and key not in os.environ:
            os.environ[key] = val


_load_dotenv()
init_db()


@st.cache_data
def _get_bg_base64() -> str:
    bg_path = Path(__file__).resolve().parent / "assets" / "bg_library.jpg"
    if not bg_path.exists():
        return ""
    return base64.b64encode(bg_path.read_bytes()).decode("ascii")


_bg_b64 = _get_bg_base64()
if _bg_b64:
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image:
                linear-gradient(180deg, rgba(14, 11, 9, 0.76) 0%, rgba(14, 11, 9, 0.88) 100%),
                url("data:image/jpeg;base64,{_bg_b64}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=Lora:ital,wght@0,400;0,500;0,600;1,400&family=JetBrains+Mono:wght@400;500&display=swap');

    :root {
        --bg-library: #12100e;
        --bg-study: #1b1713;
        --bg-card: #211c17;
        --gold-brass: #c9a25e;
        --gold-light: #e0c285;
        --parchment: #ebe3d5;
        --parchment-muted: #b5a692;
        --border-brass: rgba(201, 162, 94, 0.26);
    }

    html, body, [class*="css"], .stApp {
        font-family: 'Lora', Georgia, serif;
        color: var(--parchment);
        background-color: var(--bg-library);
    }

    section[data-testid="stSidebar"] {
        background-color: rgba(24, 20, 16, 0.92);
        backdrop-filter: blur(8px);
        border-right: 1px solid var(--border-brass);
    }

    h1, h2, h3, .memora-title {
        font-family: 'Cormorant Garamond', Georgia, serif !important;
        color: var(--gold-light) !important;
        letter-spacing: 0.02em;
    }

    .memora-header {
        border-bottom: 1px solid var(--border-brass);
        padding-bottom: 0.9rem;
        margin-bottom: 1.25rem;
    }
    .memora-kicker {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 0.18em;
        text-transform: uppercase;
        color: var(--gold-brass);
        margin-bottom: 0.25rem;
    }
    .memora-title {
        font-size: 2.65rem;
        font-weight: 700;
        line-height: 1.05;
        margin: 0;
    }
    .memora-subtitle {
        font-style: italic;
        color: var(--parchment-muted);
        margin-top: 0.35rem;
        font-size: 1.02rem;
    }

    section[data-testid="stSidebar"] [data-testid="stMetric"],
    [data-testid="stMetric"] {
        background-color: var(--bg-card);
        border: 1px solid var(--border-brass);
        border-radius: 6px;
        padding: 0.65rem 0.85rem;
    }
    [data-testid="stMetricValue"] {
        font-family: 'Cormorant Garamond', Georgia, serif;
        color: var(--gold-light);
        font-size: 1.85rem;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.4rem;
        border-bottom: 1px solid var(--border-brass);
    }
    .stTabs [data-baseweb="tab"] {
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-size: 1.12rem;
        font-weight: 600;
        color: var(--parchment-muted);
        padding: 0.5rem 0.95rem;
        border-radius: 4px 4px 0 0;
    }
    .stTabs [aria-selected="true"] {
        color: var(--gold-light) !important;
        background-color: rgba(201, 162, 94, 0.08);
        border-bottom: 2px solid var(--gold-brass) !important;
    }

    div[data-testid="stExpander"] {
        background-color: var(--bg-card);
        border: 1px solid var(--border-brass);
        border-radius: 6px;
    }

    .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div {
        background-color: #161310 !important;
        border: 1px solid var(--border-brass) !important;
        color: var(--parchment) !important;
        border-radius: 5px !important;
    }
    .stTextInput input:focus, .stTextArea textarea:focus {
        border-color: var(--gold-brass) !important;
        box-shadow: 0 0 0 1px rgba(201, 162, 94, 0.35) !important;
    }

    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
        border: 1px solid var(--border-brass);
        background-color: var(--bg-card);
        color: var(--parchment);
        border-radius: 5px;
        font-family: 'Lora', Georgia, serif;
        transition: all 0.2s ease;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {
        border-color: var(--gold-brass);
        color: var(--gold-light);
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(201, 162, 94, 0.14);
    }
    .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
        background: linear-gradient(135deg, #8b6935, #c9a25e);
        color: #12100e;
        font-weight: 600;
        border: none;
    }
    .stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {
        filter: brightness(1.08);
        color: #12100e;
        transform: translateY(-1px);
        box-shadow: 0 4px 16px rgba(201, 162, 94, 0.28);
    }

    div[data-testid="stChatMessage"] {
        background-color: var(--bg-card);
        border: 1px solid var(--border-brass);
        border-radius: 8px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.75rem;
    }

    .source-badge {
        display: inline-block;
        padding: 2px 9px;
        border-radius: 999px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.7rem;
        font-weight: 500;
        letter-spacing: 0.06em;
        margin-right: 6px;
    }
    .badge-note {
        background-color: #3a2024;
        color: #e8c2c7;
        border: 1px solid rgba(232, 194, 199, 0.25);
    }
    .badge-pdf {
        background-color: #1c3126;
        color: #bfe0cb;
        border: 1px solid rgba(191, 224, 203, 0.25);
    }
    .memora-highlight {
        background-color: rgba(201, 162, 94, 0.28);
        color: #f7ead2;
        padding: 1px 4px;
        border-radius: 3px;
    }
    .flashcard-box {
        background: linear-gradient(145deg, #211c17, #181410);
        border: 1px solid var(--border-brass);
        border-left: 3px solid var(--gold-brass);
        border-radius: 8px;
        padding: 1.5rem 1.75rem;
        margin: 0.75rem 0;
        min-height: 150px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .flashcard-back {
        background: linear-gradient(145deg, #241f18, #1a1712);
        border: 1px solid var(--gold-brass);
        border-left: 4px solid #7aa68b;
        border-radius: 8px;
        padding: 1.5rem 1.75rem;
        margin: 0.75rem 0;
        min-height: 150px;
        box-shadow: 0 8px 24px rgba(201, 162, 94, 0.12);
    }

    code {
        font-family: 'JetBrains Mono', monospace;
        color: var(--gold-light);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _render_roadmap_svg(nodes: list[dict], edges: list[dict]) -> str:
    """Render an interactive-styled Dark Academia SVG directed graph for the AI roadmap."""
    stage_names = {1: "I. Foundations", 2: "II. Core Concepts", 3: "III. Synthesis", 4: "IV. Mastery"}
    stages: dict[int, list[dict]] = {1: [], 2: [], 3: [], 4: []}
    for n in nodes:
        stages[max(1, min(4, int(n.get("stage", 1))))].append(n)

    active_stages = [s for s in (1, 2, 3, 4) if stages[s]]
    col_count = max(1, len(active_stages))
    max_rows = max((len(stages[s]) for s in active_stages), default=1)
    width = max(760, col_count * 220)
    height = max(280, max_rows * 110 + 75)

    node_w, node_h = 175, 58
    coords: dict[str, tuple[float, float]] = {}
    stage_headers: list[str] = []

    for col_idx, stg in enumerate(active_stages):
        x = 30 + col_idx * ((width - 60 - node_w) / max(1, col_count - 1)) if col_count > 1 else (width - node_w) / 2
        stage_headers.append(
            f"<text x='{x + node_w / 2:.1f}' y='28' text-anchor='middle' "
            f"fill='#c9a25e' font-family='JetBrains Mono, monospace' font-size='11' "
            f"letter-spacing='1.5'>{html.escape(stage_names.get(stg, f'Stage {stg}'))}</text>"
        )
        col_nodes = stages[stg]
        usable_h = height - 70
        for row_idx, node in enumerate(col_nodes):
            y = 55 + (row_idx + 0.5) * (usable_h / len(col_nodes)) - node_h / 2
            coords[node["id"]] = (x, y)

    edge_paths: list[str] = []
    for edge in edges:
        if edge["from"] not in coords or edge["to"] not in coords:
            continue
        x1, y1 = coords[edge["from"]]
        x2, y2 = coords[edge["to"]]
        sx, sy = x1 + node_w, y1 + node_h / 2
        ex, ey = x2, y2 + node_h / 2
        if ex < sx:
            sx, ex = x1 + node_w / 2, x2 + node_w / 2
            sy, ey = y1 + node_h, y2
        cx = (sx + ex) / 2
        edge_paths.append(
            f"<path d='M {sx:.1f} {sy:.1f} C {cx:.1f} {sy:.1f}, {cx:.1f} {ey:.1f}, {ex:.1f} {ey:.1f}' "
            f"fill='none' stroke='rgba(201,162,94,0.55)' stroke-width='2' marker-end='url(#brass-arrow)' />"
        )

    node_boxes: list[str] = []
    for node in nodes:
        if node["id"] not in coords:
            continue
        x, y = coords[node["id"]]
        label = html.escape(node["label"])
        desc = html.escape(node.get("description", ""))
        node_boxes.append(
            f"<g>"
            f"<title>{desc}</title>"
            f"<rect x='{x:.1f}' y='{y:.1f}' width='{node_w}' height='{node_h}' rx='7' "
            f"fill='#211c17' stroke='#c9a25e' stroke-width='1.4' />"
            f"<text x='{x + node_w / 2:.1f}' y='{y + node_h / 2 + 4:.1f}' text-anchor='middle' "
            f"fill='#ebe3d5' font-family='Lora, Georgia, serif' font-size='12.5' font-weight='600'>"
            f"{label[:24]}</text>"
            f"</g>"
        )

    return (
        f"<div style='overflow-x:auto;background:rgba(18,16,14,0.85);border:1px solid rgba(201,162,94,0.26);"
        f"border-radius:8px;padding:0.75rem;'>"
        f"<svg viewBox='0 0 {width} {height}' width='100%' style='min-width:680px;display:block;'>"
        f"<defs><marker id='brass-arrow' viewBox='0 0 10 10' refX='9' refY='5' "
        f"markerWidth='6' markerHeight='6' orient='auto-start-reverse'>"
        f"<path d='M 0 1 L 10 5 L 0 9 z' fill='#c9a25e' /></marker></defs>"
        f"{''.join(stage_headers)}{''.join(edge_paths)}{''.join(node_boxes)}"
        f"</svg></div>"
    )


def _load_sample_notes() -> None:
    samples = [
        (
            "MEMORA AI Project Overview",
            "MEMORA AI is a personal knowledge assistant that stores notes and PDFs in SQLite, "
            "retrieves relevant passages using TF-IDF and cosine similarity, and answers questions "
            "or generates summaries using either local extractive matching or an external LLM API.",
            "project, ai, overview",
        ),
        (
            "Machine Learning Study Notes",
            "TF-IDF stands for Term Frequency-Inverse Document Frequency. It weights words higher "
            "when they appear frequently in a document but rarely across the entire corpus. "
            "Cosine similarity measures the angle between two TF-IDF vectors to find relevant matches.",
            "ml, nlp, study",
        ),
    ]
    for title, content, tags in samples:
        add_note(title=title, content=content, tags=tags)


# --- Sidebar ---
with st.sidebar:
    st.markdown("## 🕯️ MEMORA AI")
    st.caption("Personal Study & Document Archive")

    notes_list = get_notes()
    docs_list = get_documents()

    col_s1, col_s2 = st.columns(2)
    col_s1.metric("Notes", len(notes_list))
    col_s2.metric("PDFs", len(docs_list))

    st.divider()
    st.subheader("AI Engine Settings")
    mode_label = st.radio(
        "Answer & Summary Mode",
        ["Local TF-IDF (Offline)", "Gemini API", "OpenAI API"],
        index=0,
        help="Local TF-IDF works offline with zero API setup. Add an API key for generative LLM answers.",
    )

    provider = "local"
    api_key = ""
    if mode_label == "Gemini API":
        provider = "gemini"
        api_key = st.text_input(
            "Gemini API Key",
            value=os.environ.get("GEMINI_API_KEY", ""),
            type="password",
            placeholder="AIza...",
        )
    elif mode_label == "OpenAI API":
        provider = "openai"
        api_key = st.text_input(
            "OpenAI API Key",
            value=os.environ.get("OPENAI_API_KEY", ""),
            type="password",
            placeholder="sk-...",
        )

    if provider in ("gemini", "openai"):
        if not api_key.strip():
            st.warning("Paste your API key above and press Enter to enable this model.")
        else:
            if st.button("Test API Connection", use_container_width=True):
                ok, msg = test_api_connection(provider, api_key)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

    top_k = st.slider("Retrieved passages (Top-K)", min_value=2, max_value=8, value=4)

    st.divider()
    if st.button("Load Sample Notes", use_container_width=True):
        _load_sample_notes()
        st.success("Added 2 sample notes!")
        st.rerun()


# --- Main Interface ---
st.markdown(
    """
    <div class="memora-header">
        <div class="memora-kicker">Ex Libris • Personal Knowledge Archive</div>
        <h1 class="memora-title">MEMORA AI</h1>
        <div class="memora-subtitle">Preserve your notes, index manuscripts, inquire with precision, and distill key insights.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_ask, tab_notes, tab_pdfs, tab_summarize, tab_study, tab_analytics = st.tabs(
    [
        "💬 Ask AI",
        "📝 Notes",
        "📄 PDFs",
        "✨ Summarize",
        "🃏 Flashcards & Quiz",
        "📊 Knowledge Map",
    ]
)

# --- Tab 1: Ask AI ---
with tab_ask:
    st.subheader("Ask Questions About Your Notes & PDFs")
    all_items = get_all_knowledge_items()

    if not all_items:
        st.info("Your archive is empty. Add a note or upload a PDF (or click 'Load Sample Notes' in the sidebar).")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    quick_prompt_clicked = ""
    if all_items:
        st.caption("Quick Inquiry Prompts:")
        qp_cols = st.columns(3)
        sample_prompts = [
            "What are the main concepts in my archive?",
            f"Summarize {all_items[0]['title']}",
            "What key definitions should I remember?",
        ]
        for q_idx, q_text in enumerate(sample_prompts):
            if qp_cols[q_idx].button(q_text, key=f"qp_btn_{q_idx}", use_container_width=True):
                quick_prompt_clicked = q_text

    col_q1, col_q2, col_q3 = st.columns([4, 1.3, 1.2])
    with col_q2:
        if st.session_state.chat_history:
            transcript_md = "# MEMORA AI — Study Q&A Transcript\n\n" + "\n\n---\n\n".join(
                f"### Q: {e['question']}\n\n**Answer ({e['mode_used']}):**\n\n{e['answer']}"
                for e in st.session_state.chat_history
            )
            st.download_button(
                "📥 Export Q&A",
                data=transcript_md,
                file_name="memora_qa_session.md",
                mime="text/markdown",
                use_container_width=True,
            )
    with col_q3:
        if st.button("Clear Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

    for entry in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(entry["question"])
        with st.chat_message("assistant"):
            st.markdown(entry["answer"])
            st.caption(f"Mode: {entry['mode_used']}")
            if entry.get("fallback_note"):
                st.warning(entry["fallback_note"])
            if entry.get("sources"):
                with st.expander(f"View {len(entry['sources'])} retrieved source(s)"):
                    for idx, src in enumerate(entry["sources"], start=1):
                        badge_cls = "badge-note" if src["source_type"] == "note" else "badge-pdf"
                        pct = min(100, max(1, int(round(src["score"] * 100))))
                        st.markdown(
                            f"**{idx}.** <span class='source-badge {badge_cls}'>{src['source_type'].upper()}</span> "
                            f"**{src['title']}** — `{pct}% match`",
                            unsafe_allow_html=True,
                        )
                        st.progress(min(1.0, max(0.01, float(src["score"]))))
                        highlighted = highlight_keywords(src["chunk"], entry["question"])
                        st.markdown(highlighted, unsafe_allow_html=True)
                        st.write("")

    question = st.chat_input("Ask a question about your saved notes or PDFs...")
    active_query = quick_prompt_clicked or question
    if active_query:
        result = answer_question(
            query=active_query,
            items=all_items,
            provider=provider,
            api_key=api_key,
            top_k=top_k,
        )
        st.session_state.chat_history.append(
            {
                "question": active_query,
                "answer": result["answer"],
                "sources": result["sources"],
                "mode_used": result["mode_used"],
                "fallback_note": result["fallback_note"],
            }
        )
        st.rerun()

# --- Tab 2: Notes ---
with tab_notes:
    col_create, col_list = st.columns([1, 1.3], gap="large")

    with col_create:
        st.subheader("Write a New Note")
        with st.form("new_note_form", clear_on_submit=True):
            note_title = st.text_input("Title", placeholder="e.g., Lecture 3: Neural Networks")
            note_tags = st.text_input("Tags (optional)", placeholder="e.g., ai, lecture, exam")
            note_content = st.text_area(
                "Content",
                height=210,
                placeholder="Write your personal notes here...",
            )
            submitted = st.form_submit_button("Save Note", type="primary", use_container_width=True)
            if submitted:
                if not note_title.strip() or not note_content.strip():
                    st.error("Please enter both a title and content.")
                else:
                    add_note(note_title, note_content, note_tags)
                    st.success(f"Saved note '{note_title.strip()}'!")
                    st.rerun()

    with col_list:
        st.subheader("Saved Notes")
        search_term = st.text_input("Search notes", placeholder="Filter by title, content, or tags...")

        available_tags = get_all_tags()
        selected_tag = ""
        if available_tags:
            picked = st.pills(
                "Filter by tag",
                available_tags,
                selection_mode="single",
                key="note_tag_filter",
            )
            selected_tag = picked or ""

        filtered_notes = get_notes(search=search_term, tag=selected_tag)

        if not filtered_notes:
            st.info("No matching notes found.")
        else:
            for note in filtered_notes:
                pin_prefix = "📌 " if note.get("pinned") else "📝 "
                tag_suffix = f"  •  `{note['tags']}`" if note["tags"] else ""
                with st.expander(f"{pin_prefix}{note['title']}{tag_suffix}"):
                    st.caption(f"Updated: {note['updated_at']}")
                    edit_title = st.text_input(
                        "Title", value=note["title"], key=f"edit_title_{note['id']}"
                    )
                    edit_tags = st.text_input(
                        "Tags", value=note["tags"], key=f"edit_tags_{note['id']}"
                    )
                    edit_content = st.text_area(
                        "Content", value=note["content"], height=140, key=f"edit_content_{note['id']}"
                    )
                    c1, c2, c3, c4 = st.columns(4)
                    if c1.button("Update", key=f"upd_{note['id']}", use_container_width=True):
                        if edit_title.strip() and edit_content.strip():
                            update_note(note["id"], edit_title, edit_content, edit_tags)
                            st.success("Note updated.")
                            st.rerun()
                        else:
                            st.error("Title and content cannot be empty.")
                    pin_label = "Unpin" if note.get("pinned") else "📌 Pin"
                    if c2.button(pin_label, key=f"pin_{note['id']}", use_container_width=True):
                        toggle_pin_note(note["id"])
                        st.rerun()
                    note_md = f"# {note['title']}\n\n*Tags: {note['tags']}*\n\n{note['content']}\n"
                    c3.download_button(
                        "📥 Export",
                        data=note_md,
                        file_name=f"{note['title'].lower().replace(' ', '_')[:30]}.md",
                        mime="text/markdown",
                        key=f"exp_note_{note['id']}",
                        use_container_width=True,
                    )
                    if c4.button("Delete", key=f"del_note_{note['id']}", use_container_width=True):
                        delete_note(note["id"])
                        st.rerun()

# --- Tab 3: PDFs ---
with tab_pdfs:
    st.subheader("Upload PDF Files")
    uploaded_files = st.file_uploader(
        "Choose one or more PDF files",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        if st.button("Extract & Save Uploaded PDF(s)", type="primary"):
            saved_count = 0
            for uploaded in uploaded_files:
                try:
                    extracted_text, page_count = extract_text_from_pdf(uploaded)
                    if not extracted_text.strip():
                        st.warning(f"'{uploaded.name}' had no extractable text (it may be scanned/image-only).")
                        continue
                    add_document(uploaded.name, extracted_text, page_count)
                    saved_count += 1
                except Exception as exc:
                    st.error(f"Failed to read '{uploaded.name}': {exc}")
            if saved_count:
                st.success(f"Extracted and saved {saved_count} PDF(s)!")
                st.rerun()

    st.divider()
    st.subheader("Uploaded PDFs")
    pdfs = get_documents()
    if not pdfs:
        st.info("No PDFs uploaded yet.")
    else:
        for doc in pdfs:
            with st.expander(f"📄 {doc['filename']} ({doc['page_count']} pages)"):
                st.caption(f"Uploaded: {doc['created_at']}")
                preview = doc["content"][:1500]
                if len(doc["content"]) > 1500:
                    preview += "\n\n... [truncated preview]"
                st.text_area(
                    "Extracted Text Preview",
                    value=preview,
                    height=180,
                    disabled=True,
                    key=f"pdf_preview_{doc['id']}",
                )
                pc1, pc2 = st.columns([1, 1])
                pc1.download_button(
                    "📥 Export Extracted Text",
                    data=f"# {doc['filename']}\n\n{doc['content']}\n",
                    file_name=f"{doc['filename'].rsplit('.', 1)[0]}.md",
                    mime="text/markdown",
                    key=f"exp_pdf_{doc['id']}",
                    use_container_width=True,
                )
                if pc2.button("Delete PDF", key=f"del_pdf_{doc['id']}", use_container_width=True):
                    delete_document(doc["id"])
                    st.rerun()

# --- Tab 4: Summarize ---
with tab_summarize:
    st.subheader("Generate AI Summaries")
    items = get_all_knowledge_items()

    if not items:
        st.info("Add some notes or upload a PDF first to generate summaries.")
    else:
        options = ["All Saved Content"] + [
            f"[{item['source_type'].upper()}] {item['title']} (#{item['id']})"
            for item in items
        ]
        selected_label = st.selectbox("Select content to summarize", options, key="sum_select")
        summary_length = st.select_slider(
            "Summary Length",
            options=["Short", "Medium", "Detailed"],
            value="Medium",
        )

        if st.button("Generate Summary", type="primary"):
            if selected_label == "All Saved Content":
                target_title = "All Saved Notes & PDFs"
                target_text = "\n\n".join(
                    f"{item['title']}: {item['content']}" for item in items
                )
            else:
                idx = options.index(selected_label) - 1
                chosen = items[idx]
                target_title = chosen["title"]
                target_text = chosen["content"]

            with st.spinner("Generating summary..."):
                if selected_label == "All Saved Content" and provider == "local":
                    per_item_len = "Short" if summary_length == "Short" else "Medium"
                    sections = []
                    for item in items:
                        item_res = summarize_content(
                            text=item["content"],
                            title=item["title"],
                            length=per_item_len,
                            provider="local",
                        )
                        sections.append(
                            f"**[{item['source_type'].upper()}] {item['title']}**\n{item_res['summary']}"
                        )
                    res = {
                        "summary": "\n\n".join(sections),
                        "mode_used": "Local TF-IDF",
                        "fallback_note": None,
                    }
                else:
                    res = summarize_content(
                        text=target_text,
                        title=target_title,
                        length=summary_length,
                        provider=provider,
                        api_key=api_key,
                    )
            st.session_state["last_summary"] = {
                "title": target_title,
                "summary": res["summary"],
                "mode_used": res["mode_used"],
                "fallback_note": res.get("fallback_note"),
            }

        if "last_summary" in st.session_state:
            s_data = st.session_state["last_summary"]
            st.markdown(f"### Summary: {s_data['title']}")
            st.markdown(s_data["summary"])
            st.caption(f"Mode: {s_data['mode_used']}")
            if s_data.get("fallback_note"):
                st.warning(s_data["fallback_note"])
            st.download_button(
                "📥 Download Summary (.md)",
                data=f"# Summary: {s_data['title']}\n\n{s_data['summary']}\n",
                file_name="memora_summary.md",
                mime="text/markdown",
            )

# --- Tab 5: Flashcards & Quiz ---
with tab_study:
    st.subheader("Study Flashcards & Quiz Mode")
    study_items = get_all_knowledge_items()

    if not study_items:
        st.info("Add notes or upload PDFs to generate flashcards and quizzes.")
    else:
        study_options = ["All Saved Content"] + [
            f"[{item['source_type'].upper()}] {item['title']} (#{item['id']})"
            for item in study_items
        ]
        sc1, sc2, sc3 = st.columns([2, 1.2, 1])
        chosen_study_label = sc1.selectbox("Source Material", study_options, key="study_select")
        study_mode = sc2.radio("Study Mode", ["Flashcards", "Quiz"], horizontal=True)
        item_count = sc3.slider("Count", min_value=2, max_value=8, value=4)

        if st.button("Generate Study Deck", type="primary"):
            if chosen_study_label == "All Saved Content":
                s_title = "All Saved Notes & PDFs"
                s_text = "\n\n".join(it["content"] for it in study_items)
            else:
                idx = study_options.index(chosen_study_label) - 1
                s_title = study_items[idx]["title"]
                s_text = study_items[idx]["content"]

            with st.spinner(f"Generating {study_mode.lower()}..."):
                if study_mode == "Flashcards":
                    deck = generate_flashcards(
                        s_text, title=s_title, count=item_count, provider=provider, api_key=api_key
                    )
                    st.session_state["study_deck"] = {
                        "type": "Flashcards",
                        "title": s_title,
                        "data": deck,
                    }
                    st.session_state["fc_idx"] = 0
                    st.session_state["fc_flipped"] = False
                    st.session_state["fc_mastered"] = set()
                else:
                    quiz = generate_quiz(
                        s_text, title=s_title, count=item_count, provider=provider, api_key=api_key
                    )
                    st.session_state["study_deck"] = {
                        "type": "Quiz",
                        "title": s_title,
                        "data": quiz,
                    }

        if "study_deck" in st.session_state:
            deck_state = st.session_state["study_deck"]
            deck_payload = deck_state["data"]
            st.caption(f"Source: {deck_state['title']} • Mode: {deck_payload['mode_used']}")
            if deck_payload.get("fallback_note"):
                st.warning(deck_payload["fallback_note"])

            if deck_state["type"] == "Flashcards":
                cards = deck_payload["cards"]
                if not cards:
                    st.info("Not enough text to generate flashcards. Try adding a longer note or PDF.")
                else:
                    total_cards = len(cards)
                    cur_idx = st.session_state.get("fc_idx", 0) % total_cards
                    flipped = st.session_state.get("fc_flipped", False)
                    mastered: set[int] = st.session_state.get("fc_mastered", set())

                    fc_top1, fc_top2 = st.columns([3, 1])
                    fc_top1.progress((cur_idx + 1) / total_cards)
                    fc_top2.markdown(
                        f"**Card {cur_idx + 1} / {total_cards}** • Mastered: `{len(mastered)}/{total_cards}`"
                    )

                    active_card = cards[cur_idx]
                    is_mastered = cur_idx in mastered
                    status_tag = "✓ Mastered" if is_mastered else "Study Mode"

                    if not flipped:
                        st.markdown(
                            f"<div class='flashcard-box'>"
                            f"<div style='font-size:0.8rem;color:#c9a25e;letter-spacing:0.1em;text-transform:uppercase;'>"
                            f"Prompt • {status_tag}</div><br>"
                            f"<div style='font-size:1.12rem;'>{active_card['front'].replace(chr(10), '<br>')}</div>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"<div class='flashcard-back'>"
                            f"<div style='font-size:0.8rem;color:#9ed1b2;letter-spacing:0.1em;text-transform:uppercase;'>"
                            f"Answer • {status_tag}</div><br>"
                            f"<div style='font-size:1.08rem;'>{active_card['back'].replace(chr(10), '<br>')}</div>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )

                    nav1, nav2, nav3, nav4 = st.columns(4)
                    if nav1.button("← Previous", use_container_width=True):
                        st.session_state["fc_idx"] = (cur_idx - 1) % total_cards
                        st.session_state["fc_flipped"] = False
                        st.rerun()
                    if nav2.button("🔄 Flip Card", type="primary", use_container_width=True):
                        st.session_state["fc_flipped"] = not flipped
                        st.rerun()
                    master_label = "↻ Needs Review" if is_mastered else "✓ Mark Mastered"
                    if nav3.button(master_label, use_container_width=True):
                        if is_mastered:
                            mastered.discard(cur_idx)
                        else:
                            mastered.add(cur_idx)
                        st.session_state["fc_mastered"] = mastered
                        st.rerun()
                    if nav4.button("Next →", use_container_width=True):
                        st.session_state["fc_idx"] = (cur_idx + 1) % total_cards
                        st.session_state["fc_flipped"] = False
                        st.rerun()

                    cards_md = f"# Flashcards: {deck_state['title']}\n\n" + "\n\n".join(
                        f"### Card {i}\n**Prompt:** {c['front']}\n\n**Answer:** {c['back']}"
                        for i, c in enumerate(cards, start=1)
                    )
                    st.download_button(
                        "📥 Download Flashcards (.md)",
                        data=cards_md,
                        file_name="memora_flashcards.md",
                        mime="text/markdown",
                    )
            else:
                questions = deck_payload["questions"]
                if not questions:
                    st.info("Not enough distinct terms to build a multiple-choice quiz. Try adding more content.")
                else:
                    with st.form("quiz_form"):
                        user_answers = []
                        for idx, q in enumerate(questions):
                            st.markdown(f"**Q{idx + 1}. {q['question']}**")
                            choice = st.radio(
                                f"Select answer for Q{idx + 1}",
                                q["options"],
                                index=None,
                                key=f"quiz_q_{idx}",
                                label_visibility="collapsed",
                            )
                            user_answers.append(choice)
                            st.write("")
                        grade_btn = st.form_submit_button("Check Answers", type="primary")

                    if grade_btn:
                        score = 0
                        for idx, q in enumerate(questions):
                            correct_opt = q["options"][q["answer_index"]]
                            if user_answers[idx] == correct_opt:
                                score += 1
                                st.success(f"Q{idx + 1}: Correct! ({correct_opt})")
                            else:
                                st.error(f"Q{idx + 1}: Incorrect — Answer: **{correct_opt}**")
                            if q.get("explanation"):
                                st.caption(f"Context: {q['explanation']}")
                        st.markdown(f"### Final Score: **{score} / {len(questions)}**")

# --- Tab 6: Knowledge Map ---
with tab_analytics:
    st.subheader("🗺️ AI Graphed Study Roadmap")
    analytics_items = get_all_knowledge_items()

    if provider not in ("gemini", "openai") or not api_key.strip():
        st.info(
            "The **AI Graphed Study Roadmap** uses an LLM only (no local TF-IDF fallback). "
            "Select **Gemini API** or **OpenAI API** and enter your key in the sidebar to generate a visual learning graph."
        )
    elif not analytics_items:
        st.info("Add notes or upload PDFs first so the AI can map your study roadmap.")
    else:
        if st.button("✨ Generate AI Study Roadmap", type="primary"):
            with st.spinner("Designing your AI study roadmap..."):
                roadmap = generate_study_roadmap(analytics_items, provider=provider, api_key=api_key)
            st.session_state["ai_roadmap"] = roadmap

        if "ai_roadmap" in st.session_state:
            rm = st.session_state["ai_roadmap"]
            if not rm["ok"]:
                st.error(rm["error"])
            else:
                st.markdown(_render_roadmap_svg(rm["nodes"], rm["edges"]), unsafe_allow_html=True)
                with st.expander("View Roadmap Milestones & Descriptions"):
                    for node in sorted(rm["nodes"], key=lambda n: n["stage"]):
                        st.markdown(
                            f"- **Stage {node['stage']} — {node['label']}**: {node['description']}"
                        )

    st.divider()
    st.subheader("Knowledge Archive Analytics & Topic Map")

    if not analytics_items:
        st.info("Add notes or upload PDFs to view archive analytics and document connections.")
    else:
        analytics = compute_archive_analytics(analytics_items)
        tags_all = get_all_tags()

        m1, m2, m3 = st.columns(3)
        m1.metric("Archive Items", len(analytics_items))
        m2.metric("Total Words", analytics["total_words"])
        m3.metric("Unique Tags", len(tags_all))

        st.divider()
        ch1, ch2 = st.columns(2, gap="large")

        with ch1:
            st.markdown("#### Top Concepts (TF-IDF Weight)")
            if analytics["top_topics"]:
                df_topics = pd.DataFrame(analytics["top_topics"])
                chart_topics = (
                    alt.Chart(df_topics)
                    .mark_bar(color="#c9a25e", cornerRadiusEnd=4)
                    .encode(
                        x=alt.X("score:Q", title="TF-IDF Importance"),
                        y=alt.Y("topic:N", sort="-x", title=None),
                        tooltip=["topic", "score"],
                    )
                    .properties(height=300)
                    .configure_view(strokeWidth=0)
                    .configure_axis(labelColor="#ebe3d5", titleColor="#b5a692", gridColor="rgba(201,162,94,0.12)")
                )
                st.altair_chart(chart_topics, use_container_width=True)
            else:
                st.info("Not enough text to extract topics yet.")

        with ch2:
            st.markdown("#### Archive Volume by Document")
            df_stats = pd.DataFrame(analytics["item_stats"])
            chart_vol = (
                alt.Chart(df_stats)
                .mark_bar(cornerRadiusEnd=4)
                .encode(
                    x=alt.X("words:Q", title="Word Count"),
                    y=alt.Y("title:N", sort="-x", title=None),
                    color=alt.Color(
                        "type:N",
                        scale=alt.Scale(domain=["NOTE", "PDF"], range=["#a85d63", "#5d8a72"]),
                        legend=alt.Legend(title="Type", labelColor="#ebe3d5", titleColor="#b5a692"),
                    ),
                    tooltip=["title", "type", "words"],
                )
                .properties(height=300)
                .configure_view(strokeWidth=0)
                .configure_axis(labelColor="#ebe3d5", titleColor="#b5a692", gridColor="rgba(201,162,94,0.12)")
            )
            st.altair_chart(chart_vol, use_container_width=True)

        if analytics["similarity_pairs"]:
            st.divider()
            st.markdown("#### Document Connection Matrix (Cosine Similarity)")
            st.caption("Shows how strongly your notes and PDFs overlap in topic.")
            df_sim = pd.DataFrame(analytics["similarity_pairs"])
            heatmap = (
                alt.Chart(df_sim)
                .mark_rect()
                .encode(
                    x=alt.X("source:N", title=None),
                    y=alt.Y("target:N", title=None),
                    color=alt.Color(
                        "similarity:Q",
                        scale=alt.Scale(range=["#1b1713", "#8b6935", "#e0c285"]),
                        legend=alt.Legend(title="Similarity", labelColor="#ebe3d5", titleColor="#b5a692"),
                    ),
                    tooltip=["source", "target", "similarity"],
                )
                .properties(height=320)
                .configure_view(strokeWidth=0)
                .configure_axis(labelColor="#ebe3d5")
            )
            st.altair_chart(heatmap, use_container_width=True)
