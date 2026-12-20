"""
app.py
------
SynapseTranslate — Local-First Developer & Document Localization Studio.

Features:
- On-device neural translation (Argos Translate + Indic bridge for Marathi)
- Code & token-safe protection (`code`, ```fences```, {vars}, URLs, emails)
- Local document localization (.json i18n, .srt subtitles, .md, .txt)
- Multi-language broadcast (1 source -> up to 6 targets + JSON bundle export)
- Real one-click clipboard copy, quick language pills, voice dictation & TTS
- Minimal obsidian UI inspired by DeepL, Linear, and modern localization studios
"""

import base64
import hashlib
import io
import json
import os
import time
from typing import Optional

import streamlit as st
import streamlit.components.v1 as components

from language_routes import REQUESTED_LANGUAGES
from translator import (
    OfflineTranslator,
    TranslationError,
    parse_glossary_text,
    protect_tokens,
    run_qa_checks,
)

# Page Configuration
LOGO_FILE = os.path.join(os.path.dirname(__file__), "assets", "logo.svg")

st.set_page_config(
    page_title="SynapseTranslate — Localization Studio",
    page_icon=LOGO_FILE if os.path.exists(LOGO_FILE) else "🌐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 2026 Obsidian Minimal Design System (DeepL / Linear / Raycast inspired)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&family=Noto+Sans+Devanagari:wght@400;500;600;700&display=swap');

    /* Hide Streamlit default chrome */
    #MainMenu, header, footer,
    div[data-testid="stDecoration"],
    div[data-testid="stStatusWidget"] {
        visibility: hidden !important;
        display: none !important;
    }

    /* Root Canvas */
    .stApp {
        background-color: #090B10 !important;
        background-image:
            radial-gradient(ellipse 80% 45% at 50% -10%, rgba(56, 189, 248, 0.08), transparent 65%),
            radial-gradient(ellipse 50% 35% at 95% 5%, rgba(59, 130, 246, 0.06), transparent 60%) !important;
        color: #E5E7EB !important;
        font-family: 'Inter', 'Noto Sans Devanagari', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    .block-container {
        padding: 1.15rem 1.8rem 2.2rem 1.8rem !important;
        max-width: 1280px !important;
    }

    /* Subtle Scrollbars */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, 0.22); border-radius: 99px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(148, 163, 184, 0.4); }

    /* Top Header Bar */
    .st-topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 18px;
        margin-bottom: 16px;
        background: rgba(16, 19, 26, 0.82);
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
    }
    .st-brand {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .st-logo {
        width: 44px;
        height: 44px;
        border-radius: 12px;
        transition: transform 0.22s ease;
        flex-shrink: 0;
    }
    .st-logo:hover {
        transform: scale(1.06);
    }
    .st-title {
        font-size: 20px;
        font-weight: 800;
        letter-spacing: -0.45px;
        color: #F9FAFB;
        margin: 0;
        line-height: 1.15;
    }
    .st-title span {
        color: #38BDF8;
        font-weight: 700;
    }
    .st-subtitle {
        font-size: 12px;
        color: #9CA3AF;
        margin-top: 2px;
        font-weight: 450;
    }
    .st-status-group {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .st-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 5px 12px;
        border-radius: 999px;
        background: rgba(16, 185, 129, 0.09);
        border: 1px solid rgba(16, 185, 129, 0.25);
        color: #34D399;
        font-size: 11.5px;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
    }
    .st-status-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #10B981;
        box-shadow: 0 0 8px rgba(16, 185, 129, 0.8);
    }

    /* Clean Modern Navigation Tabs (Linear / DeepL style) */
    div[data-testid="stTabs"] button[role="tab"] {
        background: transparent !important;
        border: none !important;
        border-bottom: 2px solid transparent !important;
        border-radius: 0 !important;
        color: #9CA3AF !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        padding: 10px 14px !important;
        margin-right: 4px !important;
        transition: color 0.15s ease, border-color 0.15s ease !important;
    }
    div[data-testid="stTabs"] button[role="tab"]:hover {
        color: #F3F4F6 !important;
    }
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: #F9FAFB !important;
        border-bottom: 2px solid #38BDF8 !important;
    }
    div[data-testid="stTabs"] div[data-baseweb="tab-highlight"] {
        background-color: #38BDF8 !important;
        height: 2px !important;
    }
    div[data-testid="stTabs"] div[data-baseweb="tab-border"] {
        background-color: rgba(255, 255, 255, 0.08) !important;
    }

    /* Minimal Surface Textareas */
    div.stTextArea textarea {
        background: #10131A !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 14px !important;
        color: #F3F4F6 !important;
        font-family: 'Inter', 'Noto Sans Devanagari', sans-serif !important;
        font-size: 15.5px !important;
        line-height: 1.65 !important;
        padding: 16px 18px !important;
        transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
    }
    div.stTextArea textarea:focus {
        border-color: rgba(56, 189, 248, 0.55) !important;
        box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.12) !important;
    }
    div.stTextArea textarea::placeholder {
        color: #6B7280 !important;
    }

    /* Clean Selectboxes */
    div.stSelectbox > div > div {
        background: #10131A !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 10px !important;
        color: #F3F4F6 !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
    }

    /* Crisp Minimal Secondary Buttons */
    div.stButton > button,
    div.stDownloadButton > button {
        background: #141821 !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 10px !important;
        color: #E5E7EB !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        padding: 7px 14px !important;
        transition: all 0.16s ease !important;
        white-space: nowrap !important;
    }
    div.stButton > button:hover,
    div.stDownloadButton > button:hover {
        background: #1C2230 !important;
        border-color: rgba(255, 255, 255, 0.2) !important;
        color: #FFFFFF !important;
        transform: translateY(-1px) !important;
    }

    /* Clean Cobalt Primary Action Button */
    div.stButton > button[kind="primary"],
    div.stDownloadButton > button[kind="primary"] {
        background: #2563EB !important;
        border: 1px solid rgba(147, 197, 253, 0.28) !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        box-shadow: 0 4px 16px rgba(37, 99, 235, 0.28) !important;
    }
    div.stButton > button[kind="primary"]:hover,
    div.stDownloadButton > button[kind="primary"]:hover {
        background: #3B82F6 !important;
        box-shadow: 0 6px 22px rgba(59, 130, 246, 0.4) !important;
    }

    /* Subtle Metadata Labels & Chips */
    .st-label {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.75px;
        color: #6B7280;
        margin-bottom: 6px;
    }
    .st-chip {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 3px 9px;
        border-radius: 7px;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.07);
        color: #9CA3AF;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        margin-right: 5px;
    }
    .st-chip b, .st-chip-val {
        color: #E5E7EB;
        font-weight: 600;
    }
    .st-chip-blue {
        background: rgba(56, 189, 248, 0.09);
        border-color: rgba(56, 189, 248, 0.25);
        color: #7DD3FC;
    }
    .st-chip-green {
        background: rgba(16, 185, 129, 0.09);
        border-color: rgba(16, 185, 129, 0.25);
        color: #6EE7B7;
    }
    .st-chip-amber {
        background: rgba(245, 158, 11, 0.09);
        border-color: rgba(245, 158, 11, 0.25);
        color: #FCD34D;
    }

    /* Output Card for Batch / History */
    .st-card {
        background: #10131A;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
    .st-card-head {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
    }
    .st-card-title {
        font-size: 12.5px;
        font-weight: 700;
        color: #7DD3FC;
    }
    .st-card-meta {
        font-size: 11px;
        color: #6B7280;
        font-family: 'JetBrains Mono', monospace;
    }
    .st-card-body {
        font-size: 14px;
        color: #F3F4F6;
        line-height: 1.55;
        word-break: break-word;
    }

    /* Expander Polish */
    div[data-testid="stExpander"] {
        background: #10131A !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
    }

    /* File Uploader Polish */
    div[data-testid="stFileUploader"] section {
        background: #10131A !important;
        border: 1px dashed rgba(56, 189, 248, 0.3) !important;
        border-radius: 14px !important;
    }
</style>
""", unsafe_allow_html=True)


# --- Helpers ---
def render_copy_button(text: str, button_id: str = "copy_btn") -> None:
    """Renders a sleek, real one-click clipboard copy button with instant feedback."""
    escaped = json.dumps(text)
    components.html(
        f"""
        <style>
          html, body {{ margin: 0; padding: 0; background: transparent; overflow: hidden; height: 39px; display: flex; align-items: flex-end; }}
          button {{
            width: 100%;
            height: 36px;
            background: #141821;
            border: 1px solid rgba(255,255,255,0.09);
            border-radius: 10px;
            color: #E5E7EB;
            font-family: Inter, -apple-system, sans-serif;
            font-size: 13px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.16s ease;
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
              btn.textContent = "Select & Ctrl+C";
            }}
          }});
        </script>
        """,
        height=38,
    )


def transcribe_speech_audio(audio_bytes: bytes, lang_code: str) -> Optional[str]:
    """Transcribes user spoken voice audio into text using SpeechRecognition."""
    if not audio_bytes or len(audio_bytes) < 100:
        return None
    try:
        import speech_recognition as sr
        lang_locale_map = {
            "en": "en-US", "hi": "hi-IN", "mr": "mr-IN", "es": "es-ES",
            "fr": "fr-FR", "de": "de-DE", "it": "it-IT", "pt": "pt-BR",
            "ru": "ru-RU", "ar": "ar-SA", "zh": "zh-CN", "ja": "ja-JP",
            "ko": "ko-KR", "bn": "bn-IN", "ur": "ur-PK", "tr": "tr-TR",
        }
        target_locale = lang_locale_map.get(lang_code, "en-US")
        recognizer = sr.Recognizer()
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = recognizer.record(source)
            return recognizer.recognize_google(audio_data, language=target_locale)
    except Exception as ex:
        err_msg = str(ex)
        if "UnknownValueError" in type(ex).__name__ or not err_msg:
            st.warning("Could not detect clear speech. Please speak clearly into the microphone.")
        else:
            st.warning(f"Voice recognition note: {err_msg}")
        return None


def generate_voice_audio(text: str, lang_code: str) -> Optional[bytes]:
    """Generates speech audio using gTTS with pyttsx3 offline fallback."""
    try:
        from gtts import gTTS
        tts_lang = lang_code if lang_code in (
            "hi", "mr", "en", "es", "fr", "de", "it", "pt", "ru", "ar", "ja", "ko", "bn", "ur", "tr"
        ) else "en"
        tts = gTTS(text=text, lang=tts_lang, slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        pass

    try:
        import pyttsx3
        engine = pyttsx3.init()
        temp_file = "temp_voice_clip.wav"
        engine.save_to_file(text, temp_file)
        engine.runAndWait()
        if os.path.exists(temp_file):
            with open(temp_file, "rb") as f:
                data = f.read()
            os.remove(temp_file)
            return data
    except Exception:
        pass
    return None


@st.cache_resource
def get_translator() -> OfflineTranslator:
    return OfflineTranslator()


translator = get_translator()
registry = translator.registry

# --- Session State Initialization ---
if "pending_input_text" in st.session_state and st.session_state["pending_input_text"] is not None:
    st.session_state["user_input_area"] = st.session_state["pending_input_text"]
    st.session_state["pending_input_text"] = None

if "pending_src" in st.session_state and st.session_state["pending_src"] is not None:
    st.session_state["src_select_box"] = st.session_state["pending_src"]
    st.session_state["pending_src"] = None

if "pending_tgt" in st.session_state and st.session_state["pending_tgt"] is not None:
    st.session_state["tgt_select_box"] = st.session_state["pending_tgt"]
    st.session_state["pending_tgt"] = None

defaults = {
    "user_input_area": "Welcome {user}! Run `git pull origin main` or visit https://github.com/docs to get started.",
    "translated_text": "",
    "src_select_box": "en",
    "tgt_select_box": "mr",
    "detected_lang_label": None,
    "history": [],
    "audio_bytes": None,
    "last_transcribed_audio_hash": None,
    "last_latency_ms": None,
    "last_protected_count": 0,
    "preserve_code_toggle": True,
    "batch_results": [],
    "doc_translated": None,
    "glossary_text": "SynapseTranslate = SynapseTranslate\nGitHub = GitHub",
    "last_qa": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# Ensure src and tgt never collide when quick pills switch languages
if st.session_state["src_select_box"] == st.session_state["tgt_select_box"]:
    st.session_state["tgt_select_box"] = "en" if st.session_state["src_select_box"] != "en" else "hi"

# --- Modern Top Navigation Bar ---
installed_count = len(registry.get_installed_codes())
logo_src = ""
if os.path.exists(LOGO_FILE):
    with open(LOGO_FILE, "rb") as _lf:
        _b64 = base64.b64encode(_lf.read()).decode("utf-8")
        logo_src = f"data:image/svg+xml;base64,{_b64}"

logo_img_tag = f'<img src="{logo_src}" class="st-logo" alt="SynapseTranslate"/>' if logo_src else ""
st.markdown(
    f"""
    <div class="st-topbar">
        <div class="st-brand">
            {logo_img_tag}
            <div>
                <div class="st-title">Synapse<span>Translate</span></div>
                <div class="st-subtitle">Local-first translation &amp; localization studio — code-safe, JSON, SRT, Markdown</div>
            </div>
        </div>
        <div class="st-status-group">
            <span class="st-status-pill"><span class="st-status-dot"></span>{installed_count} local models ready</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Primary Workspace Tabs ---
tab_studio, tab_docs, tab_multi, tab_hist, tab_langs = st.tabs([
    "Translator",
    "Files & Docs",
    "Multi-Language",
    "History",
    "Languages & Engine",
])

QUICK_SRC = [("auto", "Auto"), ("en", "EN"), ("hi", "HI"), ("mr", "MR"), ("es", "ES"), ("fr", "FR")]
QUICK_TGT = [("en", "EN"), ("hi", "HI"), ("mr", "MR"), ("es", "ES"), ("fr", "FR"), ("de", "DE")]

# ==============================================================================
# TAB 1: STUDIO TRANSLATOR (DeepL-style minimal dual-pane + quick pills + copy)
# ==============================================================================
with tab_studio:
    col_src, col_mid, col_tgt = st.columns([5, 0.72, 5])

    with col_src:
        st.markdown("<div class='st-label'>Source</div>", unsafe_allow_html=True)
        # Quick 1-click source language pills
        sp_cols = st.columns(len(QUICK_SRC))
        for idx, (code, label) in enumerate(QUICK_SRC):
            with sp_cols[idx]:
                is_active = st.session_state["src_select_box"] == code
                if st.button(
                    label,
                    key=f"qsrc_{code}",
                    type="primary" if is_active else "secondary",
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
            format_func=lambda x: src_options[x],
            key="src_select_box",
            label_visibility="collapsed",
        )

        input_text = st.text_area(
            "Input text",
            placeholder="Type text, paste code strings, UI copy, or record voice below...",
            height=240,
            key="user_input_area",
            label_visibility="collapsed",
        )

    with col_mid:
        st.markdown("<div style='height: 68px;'></div>", unsafe_allow_html=True)
        if st.button("⇄", help="Swap languages and text", key="swap_btn", use_container_width=True):
            if selected_src != "auto":
                curr_in = st.session_state.get("user_input_area", "")
                curr_out = st.session_state.get("translated_text", "")
                old_src = st.session_state.get("src_select_box", "en")
                old_tgt = st.session_state.get("tgt_select_box", "mr")
                st.session_state["pending_src"] = old_tgt
                st.session_state["pending_tgt"] = old_src
                st.session_state["pending_input_text"] = curr_out
                st.session_state["translated_text"] = curr_in
                st.session_state["audio_bytes"] = None
                st.session_state["last_latency_ms"] = None
                st.rerun()

    with col_tgt:
        st.markdown("<div class='st-label'>Target</div>", unsafe_allow_html=True)
        # Quick 1-click target language pills
        tp_cols = st.columns(len(QUICK_TGT))
        for idx, (code, label) in enumerate(QUICK_TGT):
            with tp_cols[idx]:
                is_active = st.session_state["tgt_select_box"] == code
                if st.button(
                    label,
                    key=f"qtgt_{code}",
                    type="primary" if is_active else "secondary",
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
            format_func=lambda x: tgt_options[x],
            key="tgt_select_box",
            label_visibility="collapsed",
        )

    # Clean Unified Action Bar (never clips on any viewport)
    act_left, act_mid, act_right = st.columns([2.2, 2.2, 1.1])
    with act_left:
        preserve_code = st.toggle(
            "Code & token-safe",
            value=st.session_state.get("preserve_code_toggle", True),
            key="preserve_code_toggle",
            help="Protects `inline code`, ```code blocks```, {variables}, {{templates}}, URLs, and emails.",
        )
    with act_mid:
        translate_clicked = st.button("Translate", type="primary", key="trans_btn", use_container_width=True)
    with act_right:
        if st.button("Clear", key="clear_in_btn", use_container_width=True):
            st.session_state["pending_input_text"] = ""
            st.session_state["translated_text"] = ""
            st.session_state["detected_lang_label"] = None
            st.session_state["audio_bytes"] = None
            st.session_state["last_transcribed_audio_hash"] = None
            st.session_state["last_latency_ms"] = None
            st.session_state["last_protected_count"] = 0
            st.rerun()

    # Run Translation
    auto_trigger = st.session_state.pop("auto_trigger_translate", False)
    if translate_clicked or auto_trigger:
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
                    st.error("Could not auto-detect language. Please select source language manually.")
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
                    )
                    qa_result = run_qa_checks(raw_input, translated_output, glossary=active_glossary)
                    st.session_state["translated_text"] = translated_output
                    st.session_state["last_latency_ms"] = elapsed_ms
                    st.session_state["last_protected_count"] = len(token_map)
                    st.session_state["last_qa"] = qa_result
                    st.session_state["audio_bytes"] = None

                    st.session_state["history"].insert(0, {
                        "time": time.strftime("%H:%M:%S"),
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
                    })
                    st.session_state["history"] = st.session_state["history"][:30]
                except TranslationError as te:
                    st.error(f"Translation Error: {te}")
                except Exception as e:
                    st.error(f"Unexpected Error: {e}")

    # Render Source Telemetry, Presets & Voice Dictation
    with col_src:
        chars = len(input_text)
        words = len(input_text.split()) if input_text.strip() else 0
        det_html = ""
        if selected_src == "auto" and st.session_state.get("detected_lang_label"):
            det_html = f"<span class='st-chip st-chip-blue'>Detected: {st.session_state['detected_lang_label']}</span>"
        st.markdown(
            f"<div style='margin-top:4px;'>"
            f"<span class='st-chip'><b>{chars}</b> chars</span>"
            f"<span class='st-chip'><b>{words}</b> words</span>"
            f"{det_html}</div>",
            unsafe_allow_html=True,
        )

        # Compact inline sample presets
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        pr1, pr2, pr3 = st.columns(3)
        with pr1:
            if st.button("Dev string", key="p_dev", use_container_width=True):
                st.session_state["pending_input_text"] = "Hello {user}! Run `npm run build` or see https://docs.example.com."
                st.session_state["pending_src"] = "en"
                st.session_state["pending_tgt"] = "hi"
                st.rerun()
        with pr2:
            if st.button("EN → Marathi", key="p_mr", use_container_width=True):
                st.session_state["pending_input_text"] = "Artificial intelligence is transforming modern technology."
                st.session_state["pending_src"] = "en"
                st.session_state["pending_tgt"] = "mr"
                st.rerun()
        with pr3:
            if st.button("MR → English", key="p_mr_en", use_container_width=True):
                st.session_state["pending_input_text"] = "महाराष्ट्र आणि मुंबई हे भारताचे प्रमुख औद्योगिक केंद्र आहेत."
                st.session_state["pending_src"] = "mr"
                st.session_state["pending_tgt"] = "en"
                st.rerun()

        with st.expander("Glossary lock (keep brand & domain terms)", expanded=False):
            st.caption("One rule per line: `Source = Locked Target`. Applied across Translator, Files, and Multi-Language.")
            st.text_area(
                "Glossary rules",
                key="glossary_text",
                height=90,
                placeholder="SynapseTranslate = SynapseTranslate\nCheckout = Checkout",
                label_visibility="collapsed",
            )
            active_g = parse_glossary_text(st.session_state.get("glossary_text", ""))
            st.caption(f"{len(active_g)} active rule(s)")

        with st.expander("Voice dictation (speak to translate)", expanded=False):
            dict_lang_code = selected_src if selected_src != "auto" else "en"
            st.caption(f"Speak in {REQUESTED_LANGUAGES.get(dict_lang_code, dict_lang_code)} — uses cloud speech recognition.")
            voice_input = st.audio_input("Record speech", key="mic_recorder", label_visibility="collapsed")
            if voice_input is not None:
                audio_bytes = voice_input.getvalue()
                audio_hash = hashlib.md5(audio_bytes).hexdigest()
                if st.session_state.get("last_transcribed_audio_hash") != audio_hash:
                    with st.spinner("Transcribing..."):
                        transcribed = transcribe_speech_audio(audio_bytes, dict_lang_code)
                        st.session_state["last_transcribed_audio_hash"] = audio_hash
                        if transcribed:
                            st.session_state["pending_input_text"] = transcribed
                            st.session_state["auto_trigger_translate"] = True
                            st.rerun()

    # Render Target Output + Real Copy + Voice + Save
    with col_tgt:
        actual_src = selected_src
        if actual_src == "auto" and st.session_state.get("detected_lang_label"):
            match = [k for k, v in REQUESTED_LANGUAGES.items() if v == st.session_state["detected_lang_label"]]
            if match:
                actual_src = match[0]

        badge_label, badge_desc = registry.get_route_description(actual_src, selected_tgt)
        badge_cls = "st-chip-blue" if "Direct" in badge_label else "st-chip-amber"

        st.text_area(
            "Translation output",
            value=st.session_state.get("translated_text", ""),
            placeholder="Translation will appear here...",
            height=240,
            label_visibility="collapsed",
        )

        # Output metadata strip
        chips = f"<span class='st-chip {badge_cls}'>{badge_label}</span>"
        if st.session_state.get("last_latency_ms") is not None:
            chips += f"<span class='st-chip st-chip-green'>{st.session_state['last_latency_ms']} ms</span>"
        if st.session_state.get("last_protected_count", 0) > 0:
            chips += f"<span class='st-chip'><b>{st.session_state['last_protected_count']}</b> tokens kept</span>"
        last_qa = st.session_state.get("last_qa")
        if last_qa:
            qa_cls = "st-chip-green" if last_qa["status"] == "PASS" else "st-chip-amber"
            chips += f"<span class='st-chip {qa_cls}'>QA {last_qa['score']} · {last_qa['status']}</span>"
        st.markdown(f"<div style='margin-top:4px;'>{chips}</div>", unsafe_allow_html=True)

        if last_qa and last_qa["issues"]:
            for iss in last_qa["issues"]:
                st.warning(iss)

        curr_trans = st.session_state.get("translated_text", "")
        if curr_trans:
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            oc1, oc2, oc3 = st.columns([1.15, 1, 1])
            with oc1:
                render_copy_button(curr_trans, button_id="copy_studio_out")
            with oc2:
                if st.button("Listen", key="voice_btn", use_container_width=True):
                    with st.spinner("Synthesizing..."):
                        audio_data = generate_voice_audio(curr_trans, selected_tgt)
                        if audio_data:
                            st.session_state["audio_bytes"] = audio_data
                            st.rerun()
                        else:
                            st.error("Audio generation failed.")
            with oc3:
                st.download_button(
                    label="Save .txt",
                    data=curr_trans,
                    file_name=f"translation_{actual_src}_{selected_tgt}.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

        if st.session_state.get("audio_bytes"):
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            st.audio(st.session_state["audio_bytes"], format="audio/mp3", autoplay=True)


# ==============================================================================
# TAB 2: FILES & DOCS (.json i18n, .srt subtitles, .md, .txt)
# ==============================================================================
with tab_docs:
    st.markdown("<div style='font-size:15px; font-weight:700; color:#F9FAFB; margin-bottom:4px;'>Local File &amp; Document Localization</div>", unsafe_allow_html=True)
    st.caption("Translate .json (keys preserved), .srt (timestamps preserved), .md (code blocks preserved), or .txt files entirely on-device.")

    dc1, dc2, dc3 = st.columns([2, 2, 1.4])
    with dc1:
        doc_src = st.selectbox(
            "Source language",
            options=list(REQUESTED_LANGUAGES.keys()),
            format_func=lambda x: REQUESTED_LANGUAGES[x],
            index=0,
            key="doc_src_lang",
        )
    with dc2:
        doc_tgt = st.selectbox(
            "Target language",
            options=[k for k in REQUESTED_LANGUAGES.keys() if k != doc_src],
            format_func=lambda x: REQUESTED_LANGUAGES[x],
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

    # One-click sample demos so users can test immediately without uploading
    sc1, sc2, sc3 = st.columns([1.4, 1.4, 3])
    sample_payload = None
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
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe, glossary=active_glossary
                        )
                        unit_label, mime = "JSON values", "application/json"
                    elif ext == ".srt":
                        out_text, count, elapsed_ms = translator.translate_srt_content(
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe, glossary=active_glossary
                        )
                        unit_label, mime = "subtitle cues", "text/plain"
                    else:
                        out_text, count, elapsed_ms = translator.translate_markdown_content(
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe, glossary=active_glossary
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
            st.success(f"Translated {doc_res['count']} {doc_res['unit']} in {doc_res['elapsed_ms']} ms.")
            p1, p2 = st.columns(2)
            with p1:
                st.text_area("Original", value=doc_res["original"], height=250, key="doc_orig_prev")
            with p2:
                st.text_area("Translated", value=doc_res["translated"], height=250, key="doc_tr_prev")
            dl_c1, dl_c2 = st.columns([1.4, 3])
            with dl_c1:
                st.download_button(
                    label=f"Download {doc_res['name']}",
                    data=doc_res["translated"],
                    file_name=doc_res["name"],
                    mime=doc_res["mime"],
                    type="primary",
                    key="doc_download_btn",
                    use_container_width=True,
                )


# ==============================================================================
# TAB 3: MULTI-LANGUAGE BROADCAST
# ==============================================================================
with tab_multi:
    st.markdown("<div style='font-size:15px; font-weight:700; color:#F9FAFB; margin-bottom:4px;'>Multi-Language Broadcast</div>", unsafe_allow_html=True)
    st.caption("Translate a single message, UI string, or caption into up to 6 languages simultaneously and export as JSON.")

    mc1, mc2 = st.columns([1.4, 3])
    with mc1:
        multi_src = st.selectbox(
            "Source language",
            options=list(REQUESTED_LANGUAGES.keys()),
            format_func=lambda x: REQUESTED_LANGUAGES[x],
            index=0,
            key="multi_src_lang",
        )
    with mc2:
        available_targets = [k for k in REQUESTED_LANGUAGES.keys() if k != multi_src]
        default_targets = [c for c in ["hi", "mr", "es", "fr"] if c in available_targets]
        multi_tgts = st.multiselect(
            "Target languages (max 6)",
            options=available_targets,
            default=default_targets,
            max_selections=6,
            format_func=lambda x: REQUESTED_LANGUAGES[x],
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
                    multi_text, multi_src, multi_tgts, preserve_code=multi_safe, glossary=active_glossary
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
# TAB 4: HISTORY & EXPORT
# ==============================================================================
with tab_hist:
    hist_items = st.session_state.get("history", [])
    if hist_items:
        hc1, hc2, hc3 = st.columns([3, 1.1, 1])
        with hc1:
            st.caption(f"{len(hist_items)} translations in current session")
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
                st.rerun()

        for idx, item in enumerate(hist_items):
            lat = f" • {item['latency_ms']} ms" if item.get("latency_ms") else ""
            mode_tag = f" • {item['mode']}" if item.get("mode") else ""
            st.markdown(
                f"<div class='st-card'>"
                f"<div class='st-card-head'>"
                f"<span class='st-card-title'>{item['from']} → {item['to']}{mode_tag}</span>"
                f"<span class='st-card-meta'>{item['time']}{lat}</span>"
                f"</div>"
                f"<div class='st-card-body' style='color:#9CA3AF; font-size:13px; margin-bottom:4px;'>{item['src']}</div>"
                f"<div class='st-card-body'>{item['trans']}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            if st.button(f"Load into Translator #{idx+1}", key=f"load_h_{idx}"):
                st.session_state["pending_input_text"] = item["src"]
                st.session_state["translated_text"] = item["trans"]
                st.session_state["pending_src"] = item.get("src_code", "en")
                st.session_state["pending_tgt"] = item.get("tgt_code", "mr")
                st.session_state["audio_bytes"] = None
                st.session_state["last_latency_ms"] = item.get("latency_ms")
                st.rerun()
    else:
        st.info("No translations recorded yet in this session.")


# ==============================================================================
# TAB 5: LANGUAGES & ENGINE
# ==============================================================================
with tab_langs:
    st.markdown("<div style='font-size:15px; font-weight:700; color:#F9FAFB; margin-bottom:10px;'>16 Supported Languages</div>", unsafe_allow_html=True)
    grid_cols = st.columns(4)
    for i, (code, name) in enumerate(REQUESTED_LANGUAGES.items()):
        with grid_cols[i % 4]:
            st.markdown(
                f"<div class='st-card' style='padding:10px 14px;'>"
                f"<span style='color:#38BDF8; font-family:JetBrains Mono,monospace; font-size:11.5px; font-weight:700;'>{code.upper()}</span>"
                f" <span style='color:#E5E7EB; font-size:13px; font-weight:500;'>{name}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            "<div class='st-card'>"
            "<div class='st-card-title' style='margin-bottom:6px;'>Architecture</div>"
            "<div class='st-card-body' style='color:#9CA3AF; font-size:13px;'>"
            "Local CTranslate2 / OpenNMT inference via Argos Translate, plus a single-pass token-protection engine "
            "for code blocks, variables, JSON keys, and SRT timestamps. Marathi uses an Indic morphological bridge over Hindi."
            "</div></div>",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            "<div class='st-card'>"
            "<div class='st-card-title' style='color:#34D399; margin-bottom:6px;'>Privacy Boundaries</div>"
            "<div class='st-card-body' style='color:#9CA3AF; font-size:13px;'>"
            "• <b>Text, JSON, SRT &amp; Docs:</b> 100% on-device local CPU.<br>"
            "• <b>Voice dictation:</b> Uses cloud speech recognition.<br>"
            "• <b>Audio playback (TTS):</b> gTTS with offline pyttsx3 fallback."
            "</div></div>",
            unsafe_allow_html=True,
        )

st.markdown(
    "<div style='text-align:center; color:#4B5563; font-size:11.5px; padding-top:14px; border-top:1px solid rgba(255,255,255,0.06); margin-top:20px;'>"
    "SynapseTranslate • Local-First Localization Studio</div>",
    unsafe_allow_html=True,
)
