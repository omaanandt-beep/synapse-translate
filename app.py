"""
app.py
------
SynapseTranslate — 100% Local-First Developer & Document Localization Studio.

Features:
- Pure on-device neural translation (Argos Translate: OpenNMT + CTranslate2)
- Zero cloud API calls, zero telemetry, zero text logging
- Code & token-safe protection (`code`, ```fences```, {vars}, URLs, emails)
- Global Glossary Lock (`source = locked target`) enforced across all modes
- Automated Localization QA Linter (tokens, glossary, UI length expansion)
- Local File Localization (.json i18n, .srt subtitles, .md, .txt)
- Multi-Language Broadcast (1 source -> up to 6 targets + JSON bundle export)
- Persistent local history (.synapse_history.json) with instant search filter
"""

import base64
import json
import os
import time
from typing import Any, Dict, List

import streamlit as st
import streamlit.components.v1 as components

from language_routes import REQUESTED_LANGUAGES
from ollama_engine import SUPPORTED_TONES, get_preferred_model, list_ollama_models
from translator import (
    OfflineTranslator,
    TranslationError,
    parse_glossary_text,
    protect_tokens,
    run_qa_checks,
)

# Paths
BASE_DIR = os.path.dirname(__file__)
LOGO_FILE = os.path.join(BASE_DIR, "assets", "logo.svg")
HISTORY_FILE = os.path.join(BASE_DIR, ".synapse_history.json")

st.set_page_config(
    page_title="SynapseTranslate — Local Localization Studio",
    page_icon=LOGO_FILE if os.path.exists(LOGO_FILE) else "🌐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 2026 Obsidian Minimal Design System
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&family=Noto+Sans+Devanagari:wght@400;500;600;700&display=swap');

    #MainMenu, header, footer,
    div[data-testid="stDecoration"],
    div[data-testid="stStatusWidget"] {
        visibility: hidden !important;
        display: none !important;
    }

    .stApp {
        background-color: #090B10 !important;
        background-image:
            radial-gradient(ellipse 80% 45% at 50% -10%, rgba(56, 189, 248, 0.08), transparent 65%),
            radial-gradient(ellipse 50% 35% at 95% 5%, rgba(59, 130, 246, 0.05), transparent 60%) !important;
        color: #E5E7EB !important;
        font-family: 'Inter', 'Noto Sans Devanagari', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    .block-container {
        padding: 1.15rem 1.8rem 2.2rem 1.8rem !important;
        max-width: 1260px !important;
    }

    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, 0.22); border-radius: 99px; }

    /* Top Header Bar */
    .st-topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 18px;
        margin-bottom: 14px;
        background: rgba(16, 19, 26, 0.85);
        backdrop-filter: blur(18px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
    }
    .st-brand { display: flex; align-items: center; gap: 14px; }
    .st-logo { width: 42px; height: 42px; border-radius: 11px; transition: transform 0.2s ease; flex-shrink: 0; }
    .st-logo:hover { transform: scale(1.06); }
    .st-title { font-size: 20px; font-weight: 800; letter-spacing: -0.45px; color: #F9FAFB; margin: 0; line-height: 1.15; }
    .st-title span { color: #38BDF8; font-weight: 700; }
    .st-subtitle { font-size: 12px; color: #9CA3AF; margin-top: 2px; }
    .st-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 5px 12px;
        border-radius: 999px;
        background: rgba(16, 185, 129, 0.09);
        border: 1px solid rgba(16, 185, 129, 0.26);
        color: #34D399;
        font-size: 11.5px;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
    }
    .st-status-dot { width: 7px; height: 7px; border-radius: 50%; background: #10B981; box-shadow: 0 0 8px rgba(16,185,129,0.75); }

    /* Modern Underline Tabs */
    div[data-testid="stTabs"] button[role="tab"] {
        background: transparent !important;
        border: none !important;
        border-bottom: 2px solid transparent !important;
        border-radius: 0 !important;
        color: #9CA3AF !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        padding: 10px 16px !important;
        margin-right: 4px !important;
    }
    div[data-testid="stTabs"] button[role="tab"]:hover { color: #F3F4F6 !important; }
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: #F9FAFB !important;
        border-bottom: 2px solid #38BDF8 !important;
    }
    div[data-testid="stTabs"] div[data-baseweb="tab-highlight"] { background-color: #38BDF8 !important; height: 2px !important; }
    div[data-testid="stTabs"] div[data-baseweb="tab-border"] { background-color: rgba(255,255,255,0.08) !important; }

    /* Inputs & Textareas */
    div.stTextArea textarea, div.stTextInput input {
        background: #10131A !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 12px !important;
        color: #F3F4F6 !important;
        font-family: 'Inter', 'Noto Sans Devanagari', sans-serif !important;
    }
    div.stTextArea textarea { font-size: 15.5px !important; line-height: 1.65 !important; padding: 16px 18px !important; }
    div.stTextArea textarea:focus, div.stTextInput input:focus {
        border-color: rgba(56, 189, 248, 0.55) !important;
        box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.12) !important;
    }
    div.stSelectbox > div > div {
        background: #10131A !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 10px !important;
        color: #F3F4F6 !important;
        font-size: 13.5px !important;
    }

    /* Buttons */
    div.stButton > button, div.stDownloadButton > button {
        background: #141821 !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 10px !important;
        color: #E5E7EB !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        height: 38px !important;
        padding: 0 14px !important;
        transition: all 0.15s ease !important;
        white-space: nowrap !important;
    }
    div.stButton > button:hover, div.stDownloadButton > button:hover {
        background: #1C2230 !important;
        border-color: rgba(255, 255, 255, 0.22) !important;
        color: #FFFFFF !important;
    }
    div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"] {
        background: #2563EB !important;
        border: 1px solid rgba(147, 197, 253, 0.28) !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        box-shadow: 0 4px 14px rgba(37, 99, 235, 0.28) !important;
    }
    div.stButton > button[kind="primary"]:hover, div.stDownloadButton > button[kind="primary"]:hover {
        background: #3B82F6 !important;
    }

    /* Keep iframe copy button vertically flush with Streamlit buttons */
    iframe[title="streamlit_components_v1.html"] {
        display: block !important;
        margin: 0 !important;
    }

    /* Labels & Chips */
    .st-label { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.75px; color: #6B7280; margin-bottom: 6px; }
    .st-chip {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 3px 9px;
        border-radius: 7px;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.07);
        color: #9CA3AF;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        margin-right: 5px;
        margin-top: 3px;
    }
    .st-chip b { color: #E5E7EB; font-weight: 600; }
    .st-chip-blue { background: rgba(56,189,248,0.09); border-color: rgba(56,189,248,0.25); color: #7DD3FC; }
    .st-chip-green { background: rgba(16,185,129,0.09); border-color: rgba(16,185,129,0.25); color: #6EE7B7; }
    .st-chip-amber { background: rgba(245,158,11,0.09); border-color: rgba(245,158,11,0.25); color: #FCD34D; }

    /* Cards & Expanders */
    .st-card {
        background: #10131A;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 13px;
        padding: 13px 16px;
        margin-bottom: 9px;
    }
    .st-card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; }
    .st-card-title { font-size: 12.5px; font-weight: 700; color: #7DD3FC; }
    .st-card-meta { font-size: 11px; color: #6B7280; font-family: 'JetBrains Mono', monospace; }
    .st-card-body { font-size: 14px; color: #F3F4F6; line-height: 1.55; word-break: break-word; }

    div[data-testid="stExpander"] {
        background: #10131A !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
    }
    div[data-testid="stFileUploader"] section {
        background: #10131A !important;
        border: 1px dashed rgba(56, 189, 248, 0.32) !important;
        border-radius: 14px !important;
    }
</style>
""", unsafe_allow_html=True)


# --- Persistent Local History Helpers ---
def load_history() -> List[Dict[str, Any]]:
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(items: List[Dict[str, Any]]) -> None:
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(items[:50], f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def render_copy_button(text: str, button_id: str = "copy_btn") -> None:
    """Full-width clipboard copy button aligned pixel-flush with Streamlit buttons."""
    escaped = json.dumps(text)
    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
          * {{ box-sizing: border-box; margin: 0; padding: 0; }}
          html, body {{ width: 100%; height: 38px; background: transparent; overflow: hidden; }}
          button {{
            width: 100%;
            height: 38px;
            background: #141821;
            border: 1px solid rgba(255,255,255,0.09);
            border-radius: 10px;
            color: #E5E7EB;
            font-family: Inter, -apple-system, BlinkMacSystemFont, sans-serif;
            font-size: 13px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.15s ease;
          }}
          button:hover {{
            background: #1C2230;
            border-color: rgba(255,255,255,0.22);
            color: #FFFFFF;
          }}
          button.copied {{
            background: rgba(16,185,129,0.14);
            border-color: rgba(16,185,129,0.45);
            color: #34D399;
          }}
        </style>
        </head>
        <body>
          <button id="{button_id}">Copy</button>
          <script>
            const btn = document.getElementById("{button_id}");
            btn.addEventListener("click", async () => {{
              try {{
                await navigator.clipboard.writeText({escaped});
                btn.textContent = "Copied ✓";
                btn.classList.add("copied");
                setTimeout(() => {{
                  btn.textContent = "Copy";
                  btn.classList.remove("copied");
                }}, 1600);
              }} catch (e) {{
                btn.textContent = "Use Ctrl+C";
              }}
            }});
          </script>
        </body>
        </html>
        """,
        height=38,
    )


@st.cache_resource
def get_translator() -> OfflineTranslator:
    return OfflineTranslator()


translator = get_translator()
registry = translator.registry


@st.cache_data(ttl=15)
def detect_ollama_models() -> List[str]:
    return list_ollama_models()


ollama_models = detect_ollama_models()
preferred_ollama = get_preferred_model(ollama_models)

# Apply pending widget updates before widgets instantiate
for pkey, tkey in [
    ("pending_input_text", "user_input_area"),
    ("pending_src", "src_select_box"),
    ("pending_tgt", "tgt_select_box"),
]:
    if st.session_state.get(pkey) is not None:
        st.session_state[tkey] = st.session_state[pkey]
        st.session_state[pkey] = None

defaults = {
    "user_input_area": "Welcome {user}! Run `git pull origin main` or visit https://github.com/docs to get started.",
    "translated_text": "",
    "src_select_box": "en",
    "tgt_select_box": "es",
    "detected_lang_label": None,
    "history": load_history(),
    "last_latency_ms": None,
    "last_protected_count": 0,
    "preserve_code_toggle": True,
    "batch_results": [],
    "doc_translated": None,
    "glossary_text": "SynapseTranslate = SynapseTranslate\nGitHub = GitHub",
    "last_qa": None,
    "active_engine": "argos",
    "selected_tone": "Neutral",
    "selected_ollama_model": preferred_ollama or "",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

if st.session_state["src_select_box"] == st.session_state["tgt_select_box"]:
    st.session_state["tgt_select_box"] = "en" if st.session_state["src_select_box"] != "en" else "hi"

# --- Header ---
installed_count = len(registry.get_installed_codes())
logo_src = ""
if os.path.exists(LOGO_FILE):
    with open(LOGO_FILE, "rb") as _lf:
        logo_src = f"data:image/svg+xml;base64,{base64.b64encode(_lf.read()).decode('utf-8')}"

logo_tag = f'<img src="{logo_src}" class="st-logo" alt="SynapseTranslate"/>' if logo_src else ""
st.markdown(
    f"""
    <div class="st-topbar">
        <div class="st-brand">
            {logo_tag}
            <div>
                <div class="st-title">Synapse<span>Translate</span></div>
                <div class="st-subtitle">100% local developer &amp; document localization — dual-engine (Argos NMT + Ollama LLM) · CLI ready</div>
            </div>
        </div>
        <span class="st-status-pill"><span class="st-status-dot"></span>100% offline · {installed_count} models</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Compact Dual-Engine & Tone Control Bar
ec1, ec2, ec3 = st.columns([1.8, 1.8, 1.4])
with ec1:
    engine_options = ["argos", "ollama"] if ollama_models else ["argos"]
    active_engine = st.selectbox(
        "Engine",
        options=engine_options,
        format_func=lambda x: "Argos NMT (Fast CPU)" if x == "argos" else "Ollama Local LLM (High Quality)",
        key="active_engine",
        label_visibility="collapsed",
    )
with ec2:
    if active_engine == "ollama" and ollama_models:
        active_ollama_model = st.selectbox(
            "Model",
            options=ollama_models,
            key="selected_ollama_model",
            label_visibility="collapsed",
        )
    else:
        active_ollama_model = None
        st.caption("Tip: run Ollama locally (`ollama pull qwen2.5:3b`) to unlock LLM mode + tone control.")
with ec3:
    active_tone = st.selectbox(
        "Tone",
        options=SUPPORTED_TONES,
        disabled=(active_engine != "ollama"),
        key="selected_tone",
        label_visibility="collapsed",
    )

# --- 4 Focused Workspace Tabs (zero filler) ---
tab_studio, tab_docs, tab_multi, tab_hist = st.tabs([
    "Translator",
    "Files & Docs",
    "Multi-Language",
    "History",
])

QUICK_SRC = [("auto", "Auto"), ("en", "EN"), ("hi", "HI"), ("es", "ES"), ("fr", "FR"), ("mr", "MR*")]
QUICK_TGT = [("en", "EN"), ("hi", "HI"), ("es", "ES"), ("fr", "FR"), ("de", "DE"), ("mr", "MR*")]

# ==============================================================================
# TAB 1: TRANSLATOR
# ==============================================================================
with tab_studio:
    col_src, col_mid, col_tgt = st.columns([5, 0.68, 5])

    with col_src:
        st.markdown("<div class='st-label'>Source</div>", unsafe_allow_html=True)
        sp = st.columns(len(QUICK_SRC))
        for i, (code, label) in enumerate(QUICK_SRC):
            with sp[i]:
                if st.button(
                    label,
                    key=f"qsrc_{code}",
                    type="primary" if st.session_state["src_select_box"] == code else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["pending_src"] = code
                    if code != "auto" and code == st.session_state["tgt_select_box"]:
                        st.session_state["pending_tgt"] = "en" if code != "en" else "hi"
                    st.rerun()

        src_options = {"auto": "Auto-detect language"}
        src_options.update(REQUESTED_LANGUAGES)
        selected_src = st.selectbox(
            "Source language",
            options=list(src_options.keys()),
            format_func=lambda x: f"{src_options[x]} (Beta)" if x == "mr" else src_options[x],
            key="src_select_box",
            label_visibility="collapsed",
        )

        input_text = st.text_area(
            "Input text",
            placeholder="Paste text, UI copy, docs, or code strings...",
            height=245,
            key="user_input_area",
            label_visibility="collapsed",
        )

    with col_mid:
        st.markdown("<div style='height: 70px;'></div>", unsafe_allow_html=True)
        if st.button("⇄", help="Swap languages and text", key="swap_btn", use_container_width=True):
            if selected_src != "auto":
                curr_in = st.session_state.get("user_input_area", "")
                curr_out = st.session_state.get("translated_text", "")
                old_src = st.session_state.get("src_select_box", "en")
                old_tgt = st.session_state.get("tgt_select_box", "es")
                st.session_state["pending_src"] = old_tgt
                st.session_state["pending_tgt"] = old_src
                st.session_state["pending_input_text"] = curr_out
                st.session_state["translated_text"] = curr_in
                st.session_state["last_latency_ms"] = None
                st.session_state["last_qa"] = None
                st.rerun()

    with col_tgt:
        st.markdown("<div class='st-label'>Target</div>", unsafe_allow_html=True)
        tp = st.columns(len(QUICK_TGT))
        for i, (code, label) in enumerate(QUICK_TGT):
            with tp[i]:
                if st.button(
                    label,
                    key=f"qtgt_{code}",
                    type="primary" if st.session_state["tgt_select_box"] == code else "secondary",
                    use_container_width=True,
                ):
                    if code == st.session_state["src_select_box"]:
                        st.session_state["pending_src"] = "en" if code != "en" else "hi"
                    st.session_state["pending_tgt"] = code
                    st.rerun()

        tgt_options = {k: v for k, v in REQUESTED_LANGUAGES.items() if k != selected_src}
        if st.session_state["tgt_select_box"] not in tgt_options:
            st.session_state["tgt_select_box"] = next(iter(tgt_options.keys()))
        selected_tgt = st.selectbox(
            "Target language",
            options=list(tgt_options.keys()),
            format_func=lambda x: f"{tgt_options[x]} (Beta)" if x == "mr" else tgt_options[x],
            key="tgt_select_box",
            label_visibility="collapsed",
        )

    # Action Bar
    a1, a2, a3 = st.columns([2.2, 2.2, 1.0])
    with a1:
        preserve_code = st.toggle(
            "Code & token-safe",
            value=st.session_state.get("preserve_code_toggle", True),
            key="preserve_code_toggle",
            help="Protects `inline code`, ```blocks```, {vars}, {{templates}}, URLs, and emails.",
        )
    with a2:
        translate_clicked = st.button("Translate", type="primary", key="trans_btn", use_container_width=True)
    with a3:
        if st.button("Clear", key="clear_in_btn", use_container_width=True):
            st.session_state["pending_input_text"] = ""
            st.session_state["translated_text"] = ""
            st.session_state["detected_lang_label"] = None
            st.session_state["last_latency_ms"] = None
            st.session_state["last_protected_count"] = 0
            st.session_state["last_qa"] = None
            st.rerun()

    # Translate Handler
    if translate_clicked:
        raw_input = st.session_state.get("user_input_area", "")
        if not raw_input or not raw_input.strip():
            st.warning("Enter text to translate.")
        else:
            active_source = selected_src
            if active_source == "auto":
                detected = translator.detect_language(raw_input)
                if detected:
                    active_source = detected
                    st.session_state["detected_lang_label"] = REQUESTED_LANGUAGES.get(detected, detected)
                else:
                    st.error("Could not auto-detect language. Pick a source language manually.")
                    st.stop()

            with st.spinner(f"Translating to {REQUESTED_LANGUAGES.get(selected_tgt, selected_tgt)}..."):
                try:
                    active_glossary = parse_glossary_text(st.session_state.get("glossary_text", ""))
                    _, token_map = protect_tokens(raw_input) if preserve_code else (raw_input, {})
                    translated_output, route, elapsed_ms = translator.translate_safe(
                        raw_input,
                        active_source,
                        selected_tgt,
                        preserve_code=preserve_code,
                        glossary=active_glossary,
                        engine=active_engine,
                        ollama_model=active_ollama_model,
                        tone=active_tone,
                    )
                    qa_result = run_qa_checks(raw_input, translated_output, glossary=active_glossary)
                    st.session_state["translated_text"] = translated_output
                    st.session_state["last_latency_ms"] = elapsed_ms
                    st.session_state["last_protected_count"] = len(token_map)
                    st.session_state["last_qa"] = qa_result

                    entry = {
                        "time": time.strftime("%Y-%m-%d %H:%M"),
                        "mode": "Code-Safe" if preserve_code else "Standard",
                        "latency_ms": elapsed_ms,
                        "protected": len(token_map),
                        "qa_score": qa_result["score"],
                        "from": REQUESTED_LANGUAGES.get(active_source, active_source),
                        "to": REQUESTED_LANGUAGES.get(selected_tgt, selected_tgt),
                        "src_code": active_source,
                        "tgt_code": selected_tgt,
                        "src": raw_input,
                        "trans": translated_output,
                    }
                    st.session_state["history"].insert(0, entry)
                    st.session_state["history"] = st.session_state["history"][:50]
                    save_history(st.session_state["history"])
                except TranslationError as te:
                    st.error(f"Translation Error: {te}")
                except Exception as e:
                    st.error(f"Unexpected Error: {e}")

    # Source Footer (Telemetry + contextual sample + Glossary)
    with col_src:
        chars = len(input_text)
        words = len(input_text.split()) if input_text.strip() else 0
        det = ""
        if selected_src == "auto" and st.session_state.get("detected_lang_label"):
            det = f"<span class='st-chip st-chip-blue'>Detected: {st.session_state['detected_lang_label']}</span>"
        st.markdown(
            f"<span class='st-chip'><b>{chars}</b> chars</span>"
            f"<span class='st-chip'><b>{words}</b> words</span>{det}",
            unsafe_allow_html=True,
        )

        # Show sample helper ONLY when editor is empty (zero permanent clutter)
        if not input_text.strip():
            if st.button("Try dev sample", key="try_sample_btn"):
                st.session_state["pending_input_text"] = (
                    "Welcome {user}! Run `git pull origin main` or visit https://github.com/docs."
                )
                st.session_state["pending_src"] = "en"
                st.session_state["pending_tgt"] = "es"
                st.rerun()

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        with st.expander("Glossary lock (brand & domain terms)", expanded=False):
            st.caption("Format: `Source = Locked Target` (one per line). Enforced across all tabs.")
            st.text_area(
                "Glossary rules",
                key="glossary_text",
                height=90,
                placeholder="SynapseTranslate = SynapseTranslate\nCheckout = Checkout",
                label_visibility="collapsed",
            )
            st.caption(f"{len(parse_glossary_text(st.session_state.get('glossary_text', '')))} active rule(s)")

    # Target Output Pane
    with col_tgt:
        actual_src = selected_src
        if actual_src == "auto" and st.session_state.get("detected_lang_label"):
            match = [k for k, v in REQUESTED_LANGUAGES.items() if v == st.session_state["detected_lang_label"]]
            if match:
                actual_src = match[0]

        curr_trans = st.session_state.get("translated_text", "")
        st.text_area(
            "Translation output",
            value=curr_trans,
            placeholder="Translation will appear here...",
            height=245,
            label_visibility="collapsed",
        )

        # Route / Honest Beta Label / Latency / Length Diff / QA
        if active_engine == "ollama" and active_ollama_model:
            chips = f"<span class='st-chip st-chip-blue'>Ollama · {active_ollama_model} ({active_tone})</span>"
        elif "mr" in (actual_src, selected_tgt):
            chips = "<span class='st-chip st-chip-amber'>Marathi Bridge (Beta)</span>"
        else:
            badge_label, _ = registry.get_route_description(actual_src, selected_tgt)
            b_cls = "st-chip-blue" if "Direct" in badge_label else "st-chip-amber"
            chips = f"<span class='st-chip {b_cls}'>{badge_label}</span>"

        if st.session_state.get("last_latency_ms") is not None:
            chips += f"<span class='st-chip st-chip-green'>{st.session_state['last_latency_ms']} ms</span>"
        if st.session_state.get("last_protected_count", 0) > 0:
            chips += f"<span class='st-chip'><b>{st.session_state['last_protected_count']}</b> tokens kept</span>"

        last_qa = st.session_state.get("last_qa")
        if last_qa:
            q_cls = "st-chip-green" if last_qa["status"] == "PASS" else "st-chip-amber"
            exp = last_qa.get("expansion_pct", 0)
            exp_txt = f"+{exp}%" if exp >= 0 else f"{exp}%"
            chips += f"<span class='st-chip'>len {exp_txt}</span>"
            chips += f"<span class='st-chip {q_cls}'>QA {last_qa['score']} · {last_qa['status']}</span>"

        st.markdown(f"<div>{chips}</div>", unsafe_allow_html=True)

        if last_qa and last_qa["issues"]:
            for iss in last_qa["issues"]:
                st.warning(iss)

        if curr_trans:
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            oc1, oc2 = st.columns([1, 1])
            with oc1:
                render_copy_button(curr_trans, button_id="copy_studio_out")
            with oc2:
                st.download_button(
                    label="Save .txt",
                    data=curr_trans,
                    file_name=f"translation_{actual_src}_{selected_tgt}.txt",
                    mime="text/plain",
                    use_container_width=True,
                )


# ==============================================================================
# TAB 2: FILES & DOCS (.json, .srt, .md, .txt)
# ==============================================================================
with tab_docs:
    st.markdown("<div style='font-size:15px; font-weight:700; color:#F9FAFB; margin-bottom:2px;'>Local File &amp; Document Localization</div>", unsafe_allow_html=True)
    st.caption("Keys in .json, timestamps in .srt, and code blocks in .md are strictly preserved.")

    dc1, dc2, dc3 = st.columns([2, 2, 1.4])
    with dc1:
        doc_src = st.selectbox(
            "Source language",
            options=list(REQUESTED_LANGUAGES.keys()),
            format_func=lambda x: f"{REQUESTED_LANGUAGES[x]} (Beta)" if x == "mr" else REQUESTED_LANGUAGES[x],
            index=0,
            key="doc_src_lang",
        )
    with dc2:
        doc_tgt = st.selectbox(
            "Target language",
            options=[k for k in REQUESTED_LANGUAGES.keys() if k != doc_src],
            format_func=lambda x: f"{REQUESTED_LANGUAGES[x]} (Beta)" if x == "mr" else REQUESTED_LANGUAGES[x],
            key="doc_tgt_lang",
        )
    with dc3:
        st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
        doc_safe = st.toggle("Protect code/vars", value=True, key="doc_protect_code")

    uploaded = st.file_uploader(
        "Drop a .json, .srt, .md, or .txt file",
        type=["txt", "md", "srt", "json"],
        key="doc_uploader",
    )

    sc1, sc2, _ = st.columns([1.4, 1.4, 3])
    with sc1:
        if st.button("Load sample .json", key="load_s_json", use_container_width=True):
            st.session_state["sample_doc"] = (
                "en.json",
                json.dumps({
                    "app_name": "SynapseTranslate",
                    "welcome": "Welcome back, {user}!",
                    "buttons": {"save": "Save changes", "cancel": "Cancel"},
                    "version": 2,
                }, indent=2),
            )
    with sc2:
        if st.button("Load sample .srt", key="load_s_srt", use_container_width=True):
            st.session_state["sample_doc"] = (
                "demo.srt",
                "1\n00:00:01,000 --> 00:00:04,000\nWelcome to our new product demo.\n\n"
                "2\n00:00:04,500 --> 00:00:07,500\nEverything runs locally on your computer.\n",
            )

    if uploaded is not None:
        raw_content = uploaded.getvalue().decode("utf-8", errors="replace")
        file_name = uploaded.name
    elif st.session_state.get("sample_doc"):
        file_name, raw_content = st.session_state["sample_doc"]
    else:
        raw_content, file_name = None, None

    if raw_content and file_name:
        ext = os.path.splitext(file_name)[1].lower()
        base_name = os.path.splitext(file_name)[0]
        st.markdown(
            f"<span class='st-chip'><b>{file_name}</b></span>"
            f"<span class='st-chip'><b>{len(raw_content)}</b> chars</span>",
            unsafe_allow_html=True,
        )

        if st.button("Translate File", type="primary", key="translate_doc_btn"):
            with st.spinner(f"Translating {file_name} → {REQUESTED_LANGUAGES.get(doc_tgt, doc_tgt)}..."):
                try:
                    active_glossary = parse_glossary_text(st.session_state.get("glossary_text", ""))
                    if ext == ".json":
                        out_text, count, elapsed_ms = translator.translate_json_content(
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe, glossary=active_glossary,
                            engine=active_engine, ollama_model=active_ollama_model, tone=active_tone,
                        )
                        unit_label, mime = "JSON values", "application/json"
                    elif ext == ".srt":
                        out_text, count, elapsed_ms = translator.translate_srt_content(
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe, glossary=active_glossary,
                            engine=active_engine, ollama_model=active_ollama_model, tone=active_tone,
                        )
                        unit_label, mime = "subtitle cues", "text/plain"
                    else:
                        out_text, count, elapsed_ms = translator.translate_markdown_content(
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe, glossary=active_glossary,
                            engine=active_engine, ollama_model=active_ollama_model, tone=active_tone,
                        )
                        unit_label = "blocks"
                        mime = "text/markdown" if ext == ".md" else "text/plain"

                    st.session_state["doc_translated"] = {
                        "name": f"{base_name}_{doc_tgt}{ext}",
                        "original": raw_content,
                        "translated": out_text,
                        "count": count,
                        "unit": unit_label,
                        "elapsed_ms": elapsed_ms,
                        "mime": mime,
                    }
                except json.JSONDecodeError as je:
                    st.error(f"Invalid JSON: {je}")
                except Exception as ex:
                    st.error(f"Error: {ex}")

        doc_res = st.session_state.get("doc_translated")
        if doc_res:
            st.success(f"Translated {doc_res['count']} {doc_res['unit']} in {doc_res['elapsed_ms']} ms locally.")
            p1, p2 = st.columns(2)
            with p1:
                st.text_area("Original", value=doc_res["original"], height=250, key="doc_orig_prev")
            with p2:
                st.text_area("Translated", value=doc_res["translated"], height=250, key="doc_tr_prev")
            st.download_button(
                label=f"Download {doc_res['name']}",
                data=doc_res["translated"],
                file_name=doc_res["name"],
                mime=doc_res["mime"],
                type="primary",
                key="doc_download_btn",
            )


# ==============================================================================
# TAB 3: MULTI-LANGUAGE BROADCAST
# ==============================================================================
with tab_multi:
    st.markdown("<div style='font-size:15px; font-weight:700; color:#F9FAFB; margin-bottom:2px;'>Multi-Language Broadcast</div>", unsafe_allow_html=True)
    st.caption("Translate one string into up to 6 languages simultaneously and export as a single JSON bundle.")

    mc1, mc2 = st.columns([1.4, 3])
    with mc1:
        multi_src = st.selectbox(
            "Source language",
            options=list(REQUESTED_LANGUAGES.keys()),
            format_func=lambda x: f"{REQUESTED_LANGUAGES[x]} (Beta)" if x == "mr" else REQUESTED_LANGUAGES[x],
            index=0,
            key="multi_src_lang",
        )
    with mc2:
        available_targets = [k for k in REQUESTED_LANGUAGES.keys() if k != multi_src]
        default_targets = [c for c in ["es", "fr", "de", "hi"] if c in available_targets]
        multi_tgts = st.multiselect(
            "Target languages (max 6)",
            options=available_targets,
            default=default_targets,
            max_selections=6,
            format_func=lambda x: f"{REQUESTED_LANGUAGES[x]} (Beta)" if x == "mr" else REQUESTED_LANGUAGES[x],
            key="multi_tgt_langs",
        )

    multi_text = st.text_area(
        "Source message",
        value="Version 2.0 is now live! Check {link} for the release notes.",
        height=105,
        key="multi_input_text",
    )

    mb1, mb2 = st.columns([1.8, 3])
    with mb1:
        multi_safe = st.toggle("Protect code & {vars}", value=True, key="multi_protect_code")
    with mb2:
        run_multi = st.button("Translate All Selected", type="primary", key="multi_run_btn")

    if run_multi:
        if not multi_text.strip():
            st.warning("Enter text to translate.")
        elif not multi_tgts:
            st.warning("Select at least one target language.")
        else:
            with st.spinner(f"Translating into {len(multi_tgts)} languages..."):
                active_glossary = parse_glossary_text(st.session_state.get("glossary_text", ""))
                st.session_state["batch_results"] = translator.translate_batch(
                    multi_text, multi_src, multi_tgts, preserve_code=multi_safe, glossary=active_glossary,
                    engine=active_engine, ollama_model=active_ollama_model, tone=active_tone,
                )

    batch_res = st.session_state.get("batch_results", [])
    if batch_res:
        cols = st.columns(2)
        bundle = {multi_src: multi_text}
        for i, item in enumerate(batch_res):
            with cols[i % 2]:
                if item["error"]:
                    st.error(f"**{item['name']}** — {item['error']}")
                else:
                    bundle[item["code"]] = item["translation"]
                    qa_tag = ""
                    if item.get("qa"):
                        q = item["qa"]
                        qcolor = "#34D399" if q["status"] == "PASS" else "#FBBF24"
                        qa_tag = f" · <span style='color:{qcolor};'>QA {q['score']}</span>"
                    st.markdown(
                        f"<div class='st-card'>"
                        f"<div class='st-card-head'>"
                        f"<span class='st-card-title'>{item['name']} ({item['code'].upper()})</span>"
                        f"<span class='st-card-meta'>{item['elapsed_ms']} ms{qa_tag}</span>"
                        f"</div>"
                        f"<div class='st-card-body'>{item['translation']}</div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

        st.download_button(
            label="Download JSON bundle",
            data=json.dumps(bundle, ensure_ascii=False, indent=2),
            file_name="synapse_multilang_bundle.json",
            mime="application/json",
            key="multi_download_btn",
        )


# ==============================================================================
# TAB 4: PERSISTENT SEARCHABLE HISTORY
# ==============================================================================
with tab_hist:
    hist_items = st.session_state.get("history", [])
    if hist_items:
        hc1, hc2, hc3 = st.columns([3.2, 1.1, 1.0])
        with hc1:
            query = st.text_input(
                "Search history",
                placeholder="Search past translations, languages, or terms...",
                key="hist_search",
                label_visibility="collapsed",
            ).strip().lower()
        with hc2:
            st.download_button(
                "Export JSON",
                data=json.dumps(hist_items, ensure_ascii=False, indent=2),
                file_name="synapse_history.json",
                mime="application/json",
                use_container_width=True,
                key="export_hist_btn",
            )
        with hc3:
            if st.button("Clear all", key="clear_hist_btn", use_container_width=True):
                st.session_state["history"] = []
                save_history([])
                st.rerun()

        filtered = [
            item for item in hist_items
            if not query
            or query in item.get("src", "").lower()
            or query in item.get("trans", "").lower()
            or query in item.get("from", "").lower()
            or query in item.get("to", "").lower()
        ]
        st.caption(f"Showing {len(filtered)} of {len(hist_items)} saved translation(s) (persists across reloads)")

        for idx, item in enumerate(filtered):
            lat = f" · {item['latency_ms']} ms" if item.get("latency_ms") else ""
            qa_t = f" · QA {item['qa_score']}" if item.get("qa_score") is not None else ""
            st.markdown(
                f"<div class='st-card'>"
                f"<div class='st-card-head'>"
                f"<span class='st-card-title'>{item['from']} → {item['to']}</span>"
                f"<span class='st-card-meta'>{item['time']}{lat}{qa_t}</span>"
                f"</div>"
                f"<div class='st-card-body' style='color:#9CA3AF; font-size:13px; margin-bottom:4px;'>{item['src']}</div>"
                f"<div class='st-card-body'>{item['trans']}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            if st.button("Reuse", key=f"load_h_{idx}"):
                st.session_state["pending_input_text"] = item["src"]
                st.session_state["translated_text"] = item["trans"]
                st.session_state["pending_src"] = item.get("src_code", "en")
                st.session_state["pending_tgt"] = item.get("tgt_code", "es")
                st.session_state["last_latency_ms"] = item.get("latency_ms")
                st.rerun()
    else:
        st.info("No saved translations yet. Your history is stored locally on disk and survives page reloads.")

st.markdown(
    "<div style='text-align:center; color:#4B5563; font-size:11.5px; padding-top:14px; border-top:1px solid rgba(255,255,255,0.06); margin-top:22px;'>"
    "SynapseTranslate · 100% on-device Argos Translate (OpenNMT + CTranslate2) · "
    "16 languages · *MR uses Hindi bridge (Beta) · Zero cloud calls"
    "</div>",
    unsafe_allow_html=True,
)
