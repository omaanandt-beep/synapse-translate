# SynapseTranslate — Offline Neural Translation & Speech Studio

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)
![Argos Translate](https://img.shields.io/badge/Engine-Argos%20Translate-6366F1)
![Privacy](https://img.shields.io/badge/Privacy-100%25%20On--Device-22C55E)

**SynapseTranslate** is an on-device, privacy-first **Neural Machine Translation & Speech Studio** built with Python, Argos Translate, and Streamlit. It translates text across **16 languages** with smart pivot routing, voice-to-text dictation, and voice synthesis — with **zero cloud APIs or telemetry**.

---

## Key Features

- **100% On-Device Translation** — powered by local neural translation models via Argos Translate; no API keys, usage limits, or external data sharing.
- **16-Language Smart Pivot Routing** — seamlessly handles direct and pivot-routed language pairs (including high-fidelity **Marathi** translation support).
- **Voice-to-Text & Speech Synthesis** — speak your input or listen to translated output directly inside the studio interface.
- **Clean Studio Interface** — intuitive Streamlit UI with modular routing and automated unit tests.

---

## Tech Stack

- **UI:** Streamlit
- **Translation Engine:** Argos Translate (on-device NMT)
- **Routing & Core:** Python modular pipeline (`translator.py`, `language_routes.py`, `setup_models.py`)
- **Testing:** Automated test suite in `tests/`

---

## Quick Start

```bash
git clone https://github.com/omaanandt-beep/synapse-translate.git
cd synapse-translate

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
python setup_models.py
streamlit run app.py
```

---

## Author

Built by **Om Tripathi** — CodeAlpha AI Internship Portfolio Project.
