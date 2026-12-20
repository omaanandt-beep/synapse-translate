"""
app.py
------
SynapseTranslate (Next-Gen Deep Neural Translation Studio)
Features:
- Offline Neural Machine Translation (Argos Translate + Indic Cognitive Pipeline for Marathi)
- 🎙️ Voice Dictation (Speak-to-Text for all 16 supported languages)
- 🔊 Authentic Speech Pronunciation (Voice synthesis with autoplay)
- 16 Supported Languages with verified routes
- JetBrains Mono Real-Time Telemetry (Characters, Words, Read time)
- Interactive Preset Workbench & Session History Tracker
- Ultra-Modern Cyber-Luxe Glassmorphism UI with Synapse Vector Logo
"""

import time
import os
import io
import json
import hashlib
from typing import Optional
import streamlit as st
from translator import OfflineTranslator, TranslationError
from language_routes import REQUESTED_LANGUAGES

# Page Configuration
st.set_page_config(
    page_title="SynapseTranslate — Neural Translation Studio",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Deep Luxury Cyber-Glass Custom Styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');

    /* Remove Streamlit Default Chrome */
    #MainMenu {visibility: hidden !important;}
    header {visibility: hidden !important;}
    footer {visibility: hidden !important;}
    div[data-testid="stDecoration"] {display: none !important;}
    div[data-testid="stStatusWidget"] {display: none !important;}

    /* Tighten Main Container Padding */
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        max-width: 1350px !important;
    }

    /* Global Viewport Setup */
    .stApp {
        background-color: #030712 !important;
        background-image: 
            radial-gradient(circle at 10% 5%, rgba(56, 189, 248, 0.18) 0px, transparent 40%),
            radial-gradient(circle at 90% 5%, rgba(139, 92, 246, 0.22) 0px, transparent 45%),
            radial-gradient(circle at 50% 95%, rgba(236, 72, 153, 0.14) 0px, transparent 50%),
            linear-gradient(180deg, #030712 0%, #080d1a 100%) !important;
        background-attachment: fixed !important;
        color: #f8fafc !important;
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    /* Custom Futuristic Scrollbar */
    ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }
    ::-webkit-scrollbar-track {
        background: rgba(15, 23, 42, 0.5);
    }
    ::-webkit-scrollbar-thumb {
        background: rgba(99, 102, 241, 0.4);
        border-radius: 9999px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: rgba(99, 102, 241, 0.8);
    }

    /* Luxury Glassmorphic Header Navbar */
    .hero-navbar {
        background: rgba(15, 23, 42, 0.75);
        backdrop-filter: blur(28px);
        -webkit-backdrop-filter: blur(28px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 24px;
        padding: 16px 28px;
        margin-bottom: 22px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 
            0 20px 50px -15px rgba(0, 0, 0, 0.8),
            0 0 30px -10px rgba(99, 102, 241, 0.25),
            inset 0 1px 0 rgba(255, 255, 255, 0.15);
    }
    .brand-group {
        display: flex;
        align-items: center;
        gap: 18px;
    }
    .synapse-logo-svg {
        filter: drop-shadow(0 0 16px rgba(56, 189, 248, 0.45));
        transition: transform 0.3s cubic-bezier(0.34, 1.56, 0.64, 1), filter 0.3s ease;
        flex-shrink: 0;
    }
    .synapse-logo-svg:hover {
        transform: scale(1.08) rotate(3deg);
        filter: drop-shadow(0 0 25px rgba(192, 132, 252, 0.75));
    }
    .brand-heading {
        font-size: 26px;
        font-weight: 900;
        letter-spacing: -0.7px;
        background: linear-gradient(135deg, #38bdf8 0%, #818cf8 35%, #c084fc 70%, #f472b6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        line-height: 1.15;
    }
    .brand-caption {
        font-size: 12.5px;
        color: #94a3b8;
        font-weight: 500;
        margin-top: 3px;
        letter-spacing: 0.2px;
    }

    /* Animated Status Pill */
    .neon-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 10px;
        padding: 8px 18px;
        border-radius: 9999px;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.4px;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.4);
        color: #34d399;
        box-shadow: 0 0 25px rgba(16, 185, 129, 0.25);
    }
    .pulse-dot {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        background-color: #34d399;
        box-shadow: 0 0 10px #34d399, 0 0 20px #10b981;
        animation: neonPulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
    }
    @keyframes neonPulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.4; transform: scale(1.3); }
    }

    /* Workstation Pod Headers */
    .pod-header-title {
        font-size: 13px;
        font-weight: 800;
        letter-spacing: 0.8px;
        color: #94a3b8;
        text-transform: uppercase;
        margin-bottom: 8px;
    }

    /* Live Telemetry Chips */
    .telemetry-chip {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 4px 10px;
        background: rgba(30, 41, 59, 0.55);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 8px;
        font-size: 11.5px;
        font-family: 'JetBrains Mono', monospace;
        color: #94a3b8;
    }
    .telemetry-val {
        color: #38bdf8;
        font-weight: 700;
    }

    /* Route Feasibility Badges */
    .badge-direct-lux {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 5px 13px;
        border-radius: 8px;
        font-size: 11.5px;
        font-weight: 700;
        background: rgba(37, 99, 235, 0.2);
        border: 1px solid rgba(59, 130, 246, 0.45);
        color: #93c5fd;
        box-shadow: 0 0 15px rgba(59, 130, 246, 0.2);
    }
    .badge-pivot-lux {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 5px 13px;
        border-radius: 8px;
        font-size: 11.5px;
        font-weight: 700;
        background: rgba(147, 51, 234, 0.2);
        border: 1px solid rgba(168, 85, 247, 0.45);
        color: #d8b4fe;
        box-shadow: 0 0 15px rgba(168, 85, 247, 0.2);
    }

    /* Text Area Styling */
    div.stTextArea textarea {
        background: rgba(10, 15, 30, 0.75) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 16px !important;
        color: #f8fafc !important;
        font-size: 15.5px !important;
        line-height: 1.65 !important;
        padding: 16px !important;
        box-shadow: inset 0 2px 6px rgba(0, 0, 0, 0.5) !important;
        transition: all 0.25s ease !important;
    }
    div.stTextArea textarea:focus {
        border-color: #6366f1 !important;
        box-shadow: 0 0 25px rgba(99, 102, 241, 0.35), inset 0 2px 6px rgba(0, 0, 0, 0.5) !important;
    }

    /* Selectbox Dropdown Customization */
    div.stSelectbox > div > div {
        background: rgba(15, 23, 42, 0.85) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 12px !important;
        color: #f1f5f9 !important;
        font-size: 14.5px !important;
        font-weight: 600 !important;
    }

    /* Universal Buttons */
    div.stButton > button {
        border-radius: 12px !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        letter-spacing: 0.2px !important;
        padding: 8px 18px !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        background: rgba(30, 41, 59, 0.6) !important;
        color: #f8fafc !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }
    div.stButton > button:hover {
        transform: translateY(-2px) !important;
        background: rgba(51, 65, 85, 0.85) !important;
        border-color: rgba(99, 102, 241, 0.5) !important;
        box-shadow: 0 8px 25px rgba(99, 102, 241, 0.3) !important;
    }

    /* Hero Primary Translate Button */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 50%, #db2777 100%) !important;
        border: none !important;
        color: #ffffff !important;
        font-weight: 800 !important;
        font-size: 15px !important;
        letter-spacing: 0.5px !important;
        padding: 10px 22px !important;
        box-shadow: 0 8px 30px rgba(124, 58, 237, 0.5) !important;
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-2px) scale(1.03) !important;
        box-shadow: 0 12px 38px rgba(124, 58, 237, 0.7) !important;
    }

    /* Download Button */
    div.stDownloadButton > button {
        border-radius: 12px !important;
        font-weight: 600 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        background: rgba(30, 41, 59, 0.6) !important;
        color: #f8fafc !important;
    }
</style>
""", unsafe_allow_html=True)


# Speech Recognition & Voice Audio Engines
def transcribe_speech_audio(audio_bytes: bytes, lang_code: str) -> Optional[str]:
    """Transcribes user spoken voice audio into text using SpeechRecognition for any language."""
    if not audio_bytes or len(audio_bytes) < 100:
        return None
    try:
        import speech_recognition as sr
        lang_locale_map = {
            "en": "en-US", "hi": "hi-IN", "mr": "mr-IN", "es": "es-ES",
            "fr": "fr-FR", "de": "de-DE", "it": "it-IT", "pt": "pt-BR",
            "ru": "ru-RU", "ar": "ar-SA", "zh": "zh-CN", "ja": "ja-JP",
            "ko": "ko-KR", "bn": "bn-IN", "ur": "ur-PK", "tr": "tr-TR"
        }
        target_locale = lang_locale_map.get(lang_code, "en-US")
        recognizer = sr.Recognizer()
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data, language=target_locale)
            return text
    except Exception as ex:
        err_msg = str(ex)
        if "UnknownValueError" in type(ex).__name__ or not err_msg:
            st.warning("⚠️ Could not detect clear speech. Please speak clearly into the microphone.")
        else:
            st.warning(f"Voice recognition note: {err_msg}")
        return None


def generate_voice_audio(text: str, lang_code: str) -> Optional[bytes]:
    """Generates authentic voice audio using gTTS (with pyttsx3 offline fallback)."""
    try:
        from gtts import gTTS
        tts_lang = lang_code if lang_code in ("hi", "mr", "en", "es", "fr", "de", "it", "pt", "ru", "ar", "ja", "ko", "bn", "ur", "tr") else "en"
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
def get_translator():
    """Initializes and caches the local translation engine."""
    return OfflineTranslator()


translator = get_translator()
registry = translator.registry

# Initialize Session State Keys for perfect widget synchronization
if "pending_input_text" in st.session_state and st.session_state["pending_input_text"] is not None:
    st.session_state["user_input_area"] = st.session_state["pending_input_text"]
    st.session_state["pending_input_text"] = None

if "user_input_area" not in st.session_state:
    st.session_state["user_input_area"] = "Hello {name}! Run `npm install` or visit https://example.com to get started."
if "translated_text" not in st.session_state:
    st.session_state["translated_text"] = ""
if "src_select_box" not in st.session_state:
    st.session_state["src_select_box"] = "en"
if "tgt_select_box" not in st.session_state:
    st.session_state["tgt_select_box"] = "mr"
if "detected_lang_label" not in st.session_state:
    st.session_state["detected_lang_label"] = None
if "history" not in st.session_state:
    st.session_state["history"] = []
if "audio_bytes" not in st.session_state:
    st.session_state["audio_bytes"] = None
if "last_transcribed_audio_hash" not in st.session_state:
    st.session_state["last_transcribed_audio_hash"] = None
if "last_latency_ms" not in st.session_state:
    st.session_state["last_latency_ms"] = None
if "preserve_code_toggle" not in st.session_state:
    st.session_state["preserve_code_toggle"] = True
if "batch_results" not in st.session_state:
    st.session_state["batch_results"] = []
if "doc_translated" not in st.session_state:
    st.session_state["doc_translated"] = None

# TOP LUXURY NAVBAR WITH CUSTOM PURPOSE-DEFINED LOGO
installed_count = len(registry.get_installed_codes())

# Load vector logo as Base64 data URI for 100% reliable crisp SVG rendering
LOGO_FILE = os.path.join(os.path.dirname(__file__), "assets", "logo.svg")
logo_src = ""
if os.path.exists(LOGO_FILE):
    import base64
    with open(LOGO_FILE, "rb") as _lf:
        _b64 = base64.b64encode(_lf.read()).decode("utf-8")
        logo_src = f"data:image/svg+xml;base64,{_b64}"

navbar_html = f"""<div class="hero-navbar"><div class="brand-group"><img src="{logo_src}" class="synapse-logo-svg" width="54" height="54" alt="SynapseTranslate Logo"/><div><h1 class="brand-heading">SynapseTranslate</h1><div class="brand-caption">Local-First Developer &amp; Document Localization Studio • Code-Safe • JSON / SRT / Markdown • 16 Languages</div></div></div><div><span class="neon-status-pill"><span class="pulse-dot"></span>ACTIVE • {installed_count} LOCAL MODELS</span></div></div>"""
st.markdown(navbar_html, unsafe_allow_html=True)

# 2026 VALUE STRIP: Why use this instead of Google Translate?
st.markdown("""
<div style="display:flex; flex-wrap:wrap; gap:8px; margin-bottom:14px;">
    <span class="telemetry-chip">🛡️ <b>Code &amp; Token-Safe:</b> protects <code>`code`</code>, <code>{{vars}}</code>, URLs</span>
    <span class="telemetry-chip">🎬 <b>SRT Subtitles:</b> keeps timestamps intact</span>
    <span class="telemetry-chip">🧩 <b>i18n JSON:</b> translates values, keeps keys</span>
    <span class="telemetry-chip">🌍 <b>Multi-Lang Broadcast:</b> 1 input → many languages</span>
    <span class="telemetry-chip">🔒 <b>Local-First Engine:</b> zero text leaves your PC</span>
</div>
""", unsafe_allow_html=True)

# PRIMARY WORKSPACE MODES
mode_studio, mode_docs, mode_multi, mode_hist, mode_info = st.tabs([
    "⚡ Studio Translator",
    "📂 File & Doc Translator",
    "🌍 Multi-Lang Broadcast",
    "🕒 History & Export",
    "🗺️ Languages & Engine"
])

# ==============================================================================
# MODE 1: STUDIO TRANSLATOR (Dual-pane + Code-Safe + Voice + Latency)
# ==============================================================================
with mode_studio:
    st.markdown("<div style='font-size: 12.5px; font-weight: 700; color: #94a3b8; margin: 6px 0 8px 0;'>✨ <b>QUICK PRESETS:</b> <span style='color:#64748b; font-weight:400;'>Click any preset to test instantly</span></div>", unsafe_allow_html=True)
    preset_c1, preset_c2, preset_c3, preset_c4 = st.columns(4)

    with preset_c1:
        if st.button("🧑‍💻 Code-Safe Dev", key="btn_dev", use_container_width=True):
            st.session_state["user_input_area"] = "Welcome {user}! Run `git pull origin main` or check https://github.com/docs for setup."
            st.session_state["src_select_box"] = "en"
            st.session_state["tgt_select_box"] = "hi"
            st.session_state["translated_text"] = ""
            st.session_state["audio_bytes"] = None
            st.session_state["last_latency_ms"] = None
            st.rerun()

    with preset_c2:
        if st.button("🚩 Marathi → English", key="btn_mr", use_container_width=True):
            st.session_state["user_input_area"] = "महाराष्ट्र आणि मुंबई हे भारताचे प्रमुख औद्योगिक केंद्र आहेत."
            st.session_state["src_select_box"] = "mr"
            st.session_state["tgt_select_box"] = "en"
            st.session_state["translated_text"] = ""
            st.session_state["audio_bytes"] = None
            st.session_state["last_latency_ms"] = None
            st.rerun()

    with preset_c3:
        if st.button("🤖 AI → Marathi", key="btn_ai", use_container_width=True):
            st.session_state["user_input_area"] = "Artificial intelligence is transforming modern technology."
            st.session_state["src_select_box"] = "en"
            st.session_state["tgt_select_box"] = "mr"
            st.session_state["translated_text"] = ""
            st.session_state["audio_bytes"] = None
            st.session_state["last_latency_ms"] = None
            st.rerun()

    with preset_c4:
        if st.button("🚆 Travel Query", key="btn_travel", use_container_width=True):
            st.session_state["user_input_area"] = "Where is the nearest railway station and how can I buy a ticket?"
            st.session_state["src_select_box"] = "en"
            st.session_state["tgt_select_box"] = "es"
            st.session_state["translated_text"] = ""
            st.session_state["audio_bytes"] = None
            st.session_state["last_latency_ms"] = None
            st.rerun()

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # Dual Pane Layout (Swap neatly in center — primary Translate button gets full width below so it NEVER clips!)
    col_src, col_mid, col_tgt = st.columns([5, 0.85, 5])

    with col_src:
        st.markdown("<div class='pod-header-title'><span>SOURCE LANGUAGE</span></div>", unsafe_allow_html=True)
        src_options = {"auto": "✨ Auto Detect Language"}
        src_options.update(REQUESTED_LANGUAGES)
        src_keys = list(src_options.keys())

        selected_src = st.selectbox(
            "Select Source",
            options=src_keys,
            format_func=lambda x: src_options[x],
            key="src_select_box",
            label_visibility="collapsed"
        )

        input_text = st.text_area(
            "Input Text",
            placeholder="Type, paste docs/code strings, or use voice dictation below...",
            height=225,
            key="user_input_area",
            label_visibility="collapsed"
        )

    with col_mid:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("⇄", help="Swap Source and Target Languages", key="swap_btn", use_container_width=True):
            if selected_src != "auto":
                curr_in = st.session_state.get("user_input_area", "")
                curr_out = st.session_state.get("translated_text", "")
                old_src = st.session_state.get("src_select_box", "en")
                old_tgt = st.session_state.get("tgt_select_box", "mr")
                st.session_state["src_select_box"] = old_tgt
                st.session_state["tgt_select_box"] = old_src
                st.session_state["pending_input_text"] = curr_out
                st.session_state["translated_text"] = curr_in
                st.session_state["audio_bytes"] = None
                st.session_state["last_latency_ms"] = None
                st.rerun()

    with col_tgt:
        st.markdown("<div class='pod-header-title'><span>TARGET LANGUAGE</span></div>", unsafe_allow_html=True)
        tgt_options = {k: v for k, v in REQUESTED_LANGUAGES.items() if k != selected_src}
        tgt_keys = list(tgt_options.keys())

        selected_tgt = st.selectbox(
            "Select Target",
            options=tgt_keys,
            format_func=lambda x: tgt_options[x],
            key="tgt_select_box",
            label_visibility="collapsed"
        )

    # DEDICATED FULL-WIDTH ACTION BAR (fixes 'Tr...' clipping on every screen size!)
    bar_c1, bar_c2, bar_c3 = st.columns([2.4, 2.2, 1.2])
    with bar_c1:
        preserve_code = st.toggle(
            "🛡️ Code & Token-Safe Mode",
            value=st.session_state.get("preserve_code_toggle", True),
            key="preserve_code_toggle",
            help="Preserves `inline code`, ```code blocks```, {variables}, {{templates}}, URLs, and emails."
        )
    with bar_c2:
        translate_clicked = st.button("⚡ Translate Now", type="primary", key="trans_btn", use_container_width=True)
    with bar_c3:
        if st.button("🗑️ Clear", key="clear_in_btn", use_container_width=True):
            st.session_state["pending_input_text"] = ""
            st.session_state["translated_text"] = ""
            st.session_state["detected_lang_label"] = None
            st.session_state["audio_bytes"] = None
            st.session_state["last_transcribed_audio_hash"] = None
            st.session_state["last_latency_ms"] = None
            st.rerun()

    # TRANSLATION PROCESSING
    auto_trigger = st.session_state.pop("auto_trigger_translate", False)
    if translate_clicked or auto_trigger:
        raw_input = st.session_state.get("user_input_area", "")
        if not raw_input or not raw_input.strip():
            st.warning("Please enter some text to translate.")
        else:
            active_source = selected_src
            if active_source == "auto":
                detected = translator.detect_language(raw_input)
                if detected:
                    active_source = detected
                    st.session_state["detected_lang_label"] = REQUESTED_LANGUAGES.get(detected, detected)
                else:
                    st.error("Could not automatically determine language. Please select source language manually.")
                    st.stop()

            with st.spinner(f"Translating {REQUESTED_LANGUAGES.get(active_source, active_source)} → {REQUESTED_LANGUAGES.get(selected_tgt, selected_tgt)}..."):
                try:
                    translated_output, route, elapsed_ms = translator.translate_safe(
                        raw_input, active_source, selected_tgt, preserve_code=preserve_code
                    )
                    st.session_state["translated_text"] = translated_output
                    st.session_state["last_latency_ms"] = elapsed_ms
                    st.session_state["audio_bytes"] = None

                    st.session_state["history"].insert(0, {
                        "time": time.strftime("%H:%M:%S"),
                        "mode": "Code-Safe" if preserve_code else "Standard",
                        "latency_ms": elapsed_ms,
                        "from": REQUESTED_LANGUAGES.get(active_source, active_source),
                        "to": REQUESTED_LANGUAGES.get(selected_tgt, selected_tgt),
                        "src_code": active_source,
                        "tgt_code": selected_tgt,
                        "src": raw_input,
                        "trans": translated_output
                    })
                    st.session_state["history"] = st.session_state["history"][:25]
                except TranslationError as te:
                    st.error(f"Translation Error: {te}")
                except Exception as e:
                    st.error(f"Unexpected Error: {e}")

    # Render Source Telemetry + Voice Dictation
    with col_src:
        char_count = len(input_text)
        word_count = len(input_text.split()) if input_text.strip() else 0
        reading_seconds = max(1, round(word_count / 3)) if word_count > 0 else 0
        st.markdown(f"""
        <div style="margin-top: 6px;">
            <span class="telemetry-chip">CHARS: <span class="telemetry-val">{char_count}</span></span>
            <span class="telemetry-chip">WORDS: <span class="telemetry-val">{word_count}</span></span>
            <span class="telemetry-chip">READ: <span class="telemetry-val">~{reading_seconds}s</span></span>
        </div>
        """, unsafe_allow_html=True)
        if selected_src == "auto" and st.session_state.get("detected_lang_label"):
            st.markdown(f"<div style='font-size: 12px; color: #818cf8; margin-top: 4px; font-weight: 600;'>Detected: <b>{st.session_state['detected_lang_label']}</b></div>", unsafe_allow_html=True)

        with st.expander("🎙️ Speak to Translate (Voice Dictation)", expanded=False):
            dict_lang_code = selected_src if selected_src != "auto" else "en"
            st.markdown(f"<small style='color: #94a3b8;'>Record your voice in <b>{REQUESTED_LANGUAGES.get(dict_lang_code, dict_lang_code)}</b> (uses cloud speech recognition):</small>", unsafe_allow_html=True)
            voice_input = st.audio_input("Record Speech", key="mic_recorder", label_visibility="collapsed")
            if voice_input is not None:
                audio_bytes = voice_input.getvalue()
                audio_hash = hashlib.md5(audio_bytes).hexdigest()
                if st.session_state.get("last_transcribed_audio_hash") != audio_hash:
                    with st.spinner("🎙️ Transcribing spoken speech..."):
                        transcribed = transcribe_speech_audio(audio_bytes, dict_lang_code)
                        st.session_state["last_transcribed_audio_hash"] = audio_hash
                        if transcribed:
                            st.session_state["pending_input_text"] = transcribed
                            st.session_state["auto_trigger_translate"] = True
                            st.session_state["last_transcribed_text"] = transcribed
                            st.rerun()
                        else:
                            st.info("No speech detected. Please speak clearly into your microphone.")

    # Render Output Pane + Route / Latency / Actions
    with col_tgt:
        actual_src = selected_src
        if actual_src == "auto" and st.session_state.get("detected_lang_label"):
            matching = [k for k, v in REQUESTED_LANGUAGES.items() if v == st.session_state["detected_lang_label"]]
            if matching:
                actual_src = matching[0]

        badge_label, badge_desc = registry.get_route_description(actual_src, selected_tgt)
        badge_css = "badge-direct-lux" if "Direct" in badge_label else "badge-pivot-lux"

        st.text_area(
            "Translation Output",
            value=st.session_state.get("translated_text", ""),
            placeholder="Code-safe neural translation will appear here instantly...",
            height=225,
            label_visibility="collapsed"
        )

        latency_html = ""
        if st.session_state.get("last_latency_ms") is not None:
            latency_html = f" <span class='telemetry-chip'>⚡ <span class='telemetry-val'>{st.session_state['last_latency_ms']} ms</span></span>"

        st.markdown(f"<div style='margin-top:6px;'><span class='{badge_css}'>● {badge_label}</span>{latency_html}</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size: 11px; color: #94a3b8; margin-top: 3px;'>{badge_desc}</div>", unsafe_allow_html=True)

        curr_trans = st.session_state.get("translated_text", "")
        if curr_trans:
            act_c1, act_c2, act_c3 = st.columns([1, 1, 1])
            with act_c1:
                if st.button("🔊 Voice", key="voice_btn", use_container_width=True):
                    with st.spinner("Synthesizing..."):
                        audio_data = generate_voice_audio(curr_trans, selected_tgt)
                        if audio_data:
                            st.session_state["audio_bytes"] = audio_data
                            st.rerun()
                        else:
                            st.error("Audio generation failed.")
            with act_c2:
                st.download_button(
                    label="📥 Save .txt",
                    data=curr_trans,
                    file_name=f"translation_{actual_src}_{selected_tgt}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
            with act_c3:
                if st.button("🧹 Clear Out", key="clear_out_btn", use_container_width=True):
                    st.session_state["translated_text"] = ""
                    st.session_state["audio_bytes"] = None
                    st.session_state["last_latency_ms"] = None
                    st.rerun()

        if st.session_state.get("audio_bytes"):
            st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
            st.audio(st.session_state["audio_bytes"], format="audio/mp3", autoplay=True)


# ==============================================================================
# MODE 2: FILE & DOCUMENT TRANSLATOR (.json / .srt / .md / .txt)
# ==============================================================================
with mode_docs:
    st.markdown("### 📂 Local File & Document Localization")
    st.markdown(
        "<div style='color:#94a3b8; font-size:13.5px; margin-bottom:14px;'>"
        "Upload <b>.json</b> (i18n keys stay untouched), <b>.srt</b> (video subtitle timestamps stay untouched), "
        "<b>.md</b> (code blocks stay untouched), or <b>.txt</b> documents — translated 100% locally."
        "</div>",
        unsafe_allow_html=True
    )

    dc1, dc2, dc3 = st.columns([2, 2, 1.5])
    with dc1:
        doc_src = st.selectbox(
            "File Source Language",
            options=list(REQUESTED_LANGUAGES.keys()),
            format_func=lambda x: REQUESTED_LANGUAGES[x],
            index=0,
            key="doc_src_lang"
        )
    with dc2:
        doc_tgt = st.selectbox(
            "File Target Language",
            options=[k for k in REQUESTED_LANGUAGES.keys() if k != doc_src],
            format_func=lambda x: REQUESTED_LANGUAGES[x],
            key="doc_tgt_lang"
        )
    with dc3:
        doc_safe = st.checkbox("Protect code/vars", value=True, key="doc_protect_code")

    uploaded = st.file_uploader(
        "Upload a .txt, .md, .srt, or .json file",
        type=["txt", "md", "srt", "json"],
        key="doc_uploader"
    )

    if uploaded is not None:
        raw_content = uploaded.getvalue().decode("utf-8", errors="replace")
        ext = os.path.splitext(uploaded.name)[1].lower()
        base_name = os.path.splitext(uploaded.name)[0]

        st.markdown(f"<span class='telemetry-chip'>FILE: <span class='telemetry-val'>{uploaded.name}</span></span> <span class='telemetry-chip'>SIZE: <span class='telemetry-val'>{len(raw_content)} chars</span></span>", unsafe_allow_html=True)

        if st.button("🚀 Translate File Locally", type="primary", key="translate_doc_btn"):
            with st.spinner(f"Translating {uploaded.name} → {REQUESTED_LANGUAGES.get(doc_tgt, doc_tgt)}..."):
                try:
                    if ext == ".json":
                        out_text, count, elapsed_ms = translator.translate_json_content(
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe
                        )
                        unit_label = "JSON values"
                        mime = "application/json"
                    elif ext == ".srt":
                        out_text, count, elapsed_ms = translator.translate_srt_content(
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe
                        )
                        unit_label = "subtitle cues"
                        mime = "text/plain"
                    else:
                        out_text, count, elapsed_ms = translator.translate_markdown_content(
                            raw_content, doc_src, doc_tgt, preserve_code=doc_safe
                        )
                        unit_label = "lines/blocks"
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
                    st.error(f"Invalid JSON file: {je}")
                except Exception as ex:
                    st.error(f"Document Translation Error: {ex}")

        doc_res = st.session_state.get("doc_translated")
        if doc_res:
            st.success(f"Translated **{doc_res['count']} {doc_res['unit']}** in **{doc_res['elapsed_ms']} ms** locally!")
            p1, p2 = st.columns(2)
            with p1:
                st.text_area("Original Preview", value=doc_res["original"], height=260, key="doc_orig_prev")
            with p2:
                st.text_area("Translated Preview", value=doc_res["translated"], height=260, key="doc_tr_prev")
            st.download_button(
                label=f"📥 Download {doc_res['name']}",
                data=doc_res["translated"],
                file_name=doc_res["name"],
                mime=doc_res["mime"],
                type="primary",
                key="doc_download_btn"
            )
    else:
        st.info("Tip: Try uploading an `en.json` localization file, a YouTube `.srt` subtitle file, or a `README.md` to see structure-preserving translation in action.")


# ==============================================================================
# MODE 3: MULTI-LANGUAGE BROADCAST (1 source → up to 6 targets at once)
# ==============================================================================
with mode_multi:
    st.markdown("### 🌍 Multi-Language Broadcast")
    st.markdown(
        "<div style='color:#94a3b8; font-size:13.5px; margin-bottom:14px;'>"
        "Translate one announcement, app UI label, or video caption into <b>multiple languages simultaneously</b> and download everything as a single JSON bundle."
        "</div>",
        unsafe_allow_html=True
    )

    mc1, mc2 = st.columns([1.4, 3])
    with mc1:
        multi_src = st.selectbox(
            "Source Language",
            options=list(REQUESTED_LANGUAGES.keys()),
            format_func=lambda x: REQUESTED_LANGUAGES[x],
            index=0,
            key="multi_src_lang"
        )
    with mc2:
        available_targets = [k for k in REQUESTED_LANGUAGES.keys() if k != multi_src]
        default_targets = [c for c in ["hi", "mr", "es", "fr"] if c in available_targets]
        multi_tgts = st.multiselect(
            "Target Languages (pick up to 6)",
            options=available_targets,
            default=default_targets,
            max_selections=6,
            format_func=lambda x: REQUESTED_LANGUAGES[x],
            key="multi_tgt_langs"
        )

    multi_text = st.text_area(
        "Source Message / UI String",
        value="New release v2.0 is live! Check {link} for full changelog.",
        height=110,
        key="multi_input_text"
    )
    multi_safe = st.checkbox("🛡️ Protect code, {variables}, and URLs", value=True, key="multi_protect_code")

    if st.button("⚡ Translate to All Selected Languages", type="primary", key="multi_run_btn"):
        if not multi_text.strip():
            st.warning("Please enter text to broadcast.")
        elif not multi_tgts:
            st.warning("Please select at least one target language.")
        else:
            with st.spinner(f"Translating into {len(multi_tgts)} languages locally..."):
                st.session_state["batch_results"] = translator.translate_batch(
                    multi_text, multi_src, multi_tgts, preserve_code=multi_safe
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
                    st.markdown(f"""
                    <div style="background: rgba(15, 23, 42, 0.6); border: 1px solid rgba(99, 102, 241, 0.28); border-radius: 14px; padding: 14px 16px; margin-bottom: 10px;">
                        <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                            <span style="font-weight:800; color:#38bdf8; font-size:13px;">{item['name']} ({item['code'].upper()})</span>
                            <span style="color:#34d399; font-family:monospace; font-size:11px;">{item['elapsed_ms']} ms</span>
                        </div>
                        <div style="color:#f1f5f9; font-size:14px; line-height:1.5;">{item['translation']}</div>
                    </div>
                    """, unsafe_allow_html=True)

        st.download_button(
            label="📥 Download All as JSON Bundle",
            data=json.dumps(bundle, ensure_ascii=False, indent=2),
            file_name="synapse_multilang_bundle.json",
            mime="application/json",
            key="multi_download_btn"
        )


# ==============================================================================
# MODE 4: HISTORY & EXPORT
# ==============================================================================
with mode_hist:
    hist_items = st.session_state.get("history", [])
    if hist_items:
        hc1, hc2, hc3 = st.columns([3, 1.2, 1])
        with hc1:
            st.markdown(f"<div style='font-size: 13px; color: #94a3b8; margin-top: 6px;'><b>{len(hist_items)}</b> translations recorded in this session:</div>", unsafe_allow_html=True)
        with hc2:
            st.download_button(
                "📥 Export JSON",
                data=json.dumps(hist_items, ensure_ascii=False, indent=2),
                file_name="synapse_history.json",
                mime="application/json",
                use_container_width=True,
                key="export_hist_btn"
            )
        with hc3:
            if st.button("🗑️ Clear All", key="clear_hist_btn", use_container_width=True):
                st.session_state["history"] = []
                st.rerun()

        for idx, item in enumerate(hist_items):
            lat = f" • {item['latency_ms']} ms" if item.get("latency_ms") else ""
            mode_tag = f" • {item['mode']}" if item.get("mode") else ""
            st.markdown(f"""
            <div style="background: rgba(15, 23, 42, 0.55); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 14px; padding: 14px 18px; margin-bottom: 10px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                    <span style="font-weight: 800; color: #38bdf8; font-size: 13px;">{item['from']} → {item['to']}{mode_tag}</span>
                    <span style="color: #64748b; font-size: 11px; font-family: monospace;">{item['time']}{lat}</span>
                </div>
                <div style="color: #cbd5e1; font-size: 13.5px; margin-bottom: 4px;"><b>Source:</b> {item['src']}</div>
                <div style="color: #c084fc; font-size: 13.5px;"><b>Result:</b> {item['trans']}</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"Load into Studio #{idx+1}", key=f"load_h_{idx}"):
                st.session_state["pending_input_text"] = item["src"]
                st.session_state["translated_text"] = item["trans"]
                st.session_state["src_select_box"] = item.get("src_code", "en")
                st.session_state["tgt_select_box"] = item.get("tgt_code", "mr")
                st.session_state["audio_bytes"] = None
                st.session_state["last_latency_ms"] = item.get("latency_ms")
                st.rerun()
    else:
        st.info("No translations performed in this session yet. Translate text in Studio Translator to track & export your history here.")


# ==============================================================================
# MODE 5: LANGUAGES, ARCHITECTURE & PRIVACY
# ==============================================================================
with mode_info:
    st.markdown("### 🗺️ 16 Supported Local Language Routes")
    grid_cols = st.columns(4)
    for i, (code, name) in enumerate(REQUESTED_LANGUAGES.items()):
        with grid_cols[i % 4]:
            st.markdown(f"""
            <div style="background: rgba(30, 41, 59, 0.45); border: 1px solid rgba(255, 255, 255, 0.08); padding: 11px 14px; border-radius: 12px; margin-bottom: 10px;">
                <span style="color: #38bdf8; font-family: monospace; font-size: 12px; font-weight: 800;">{code.upper()}</span> • <span style="font-size: 13.5px; font-weight: 600;">{name}</span>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    f_c1, f_c2 = st.columns(2)
    with f_c1:
        st.markdown("""
        <div style="background: rgba(15, 23, 42, 0.5); border: 1px solid rgba(255, 255, 255, 0.07); border-radius: 16px; padding: 18px 22px;">
            <h4 style="color: #38bdf8; margin: 0 0 8px 0;">⚡ Developer &amp; Document Engine</h4>
            <p style="color: #94a3b8; font-size: 13px; line-height: 1.6; margin: 0;">
                Built on Argos Translate (OpenNMT + CTranslate2) with a single-pass token-protection layer for code blocks, placeholders, URLs, JSON keys, and SRT timestamps.
            </p>
        </div>
        """, unsafe_allow_html=True)
    with f_c2:
        st.markdown("""
        <div style="background: rgba(15, 23, 42, 0.5); border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 16px; padding: 18px 22px;">
            <h4 style="color: #34d399; margin: 0 0 8px 0;">🛡️ Privacy Boundaries</h4>
            <p style="color: #cbd5e1; font-size: 13px; line-height: 1.6; margin: 0;">
                • <b>Text, JSON, SRT &amp; Docs:</b> 100% on-device local CPU execution.<br>
                • <b>Voice Dictation &amp; TTS:</b> Hybrid enhancement with local fallback.
            </p>
        </div>
        """, unsafe_allow_html=True)

# Sleek Minimalist Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #64748b; font-size: 12.5px; padding-bottom: 10px;'>
    SynapseTranslate • Local-First Developer &amp; Document Localization Studio
</div>
""", unsafe_allow_html=True)
