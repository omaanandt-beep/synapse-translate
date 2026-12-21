"""
ollama_engine.py
----------------
Optional 100% local LLM translation backend using Ollama (http://localhost:11434).
Zero third-party dependencies — uses Python standard library only.

Enables modern, context-aware neural translation with tone control (Neutral, Formal,
Casual, Technical Docs) and fluent Marathi/Hindi output while keeping data strictly
on-device. Falls back gracefully when Ollama is not running.
"""

import json
import urllib.error
import urllib.request
from typing import List, Optional

from language_routes import REQUESTED_LANGUAGES

DEFAULT_OLLAMA_URL = "http://localhost:11434"
SUPPORTED_TONES = ["Neutral", "Formal", "Casual", "Technical Docs"]


def list_ollama_models(
    base_url: str = DEFAULT_OLLAMA_URL,
    timeout: float = 1.2,
) -> List[str]:
    """Returns installed Ollama model names if the local daemon is reachable, else []."""
    url = f"{base_url.rstrip('/')}/api/tags"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            models = payload.get("models", [])
            return [m.get("name", "") for m in models if m.get("name")]
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return []


def translate_with_ollama(
    text: str,
    from_code: str,
    to_code: str,
    model: str,
    tone: str = "Neutral",
    base_url: str = DEFAULT_OLLAMA_URL,
    timeout: float = 60.0,
) -> str:
    """Translates text via a local Ollama model with strict placeholder preservation."""
    src_name = REQUESTED_LANGUAGES.get(from_code, from_code)
    tgt_name = REQUESTED_LANGUAGES.get(to_code, to_code)
    tone_instruction = {
        "Neutral": "Use natural, accurate, idiomatic phrasing.",
        "Formal": "Use polite, professional, formal register suitable for business or official communication.",
        "Casual": "Use friendly, natural conversational phrasing.",
        "Technical Docs": "Use clear, concise developer/documentation style. Keep technical terminology accurate.",
    }.get(tone, "Use natural, accurate, idiomatic phrasing.")

    prompt = (
        f"You are a professional localization translator.\n"
        f"Translate the text below from {src_name} ({from_code}) to {tgt_name} ({to_code}).\n"
        f"Tone: {tone_instruction}\n"
        f"CRITICAL RULES:\n"
        f"1. Output ONLY the translated text — no explanations, quotes, or preamble.\n"
        f"2. Preserve every placeholder token like ZXQ0XZ, ZXQ1XZ EXACTLY unchanged.\n"
        f"3. Preserve line breaks and punctuation structure.\n\n"
        f"TEXT:\n{text}"
    )

    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.1},
    }).encode("utf-8")

    url = f"{base_url.rstrip('/')}/api/generate"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
        translated = (payload.get("response") or "").strip()
        if not translated:
            raise RuntimeError(f"Ollama model '{model}' returned an empty response.")
        return translated


def post_edit_with_ollama(
    source_text: str,
    bad_translation: str,
    qa_issues: List[str],
    from_code: str,
    to_code: str,
    model: str,
    base_url: str = DEFAULT_OLLAMA_URL,
    timeout: float = 60.0,
) -> str:
    """Re-prompts local Ollama with the exact QA failure(s) to repair a translation."""
    src_name = REQUESTED_LANGUAGES.get(from_code, from_code)
    tgt_name = REQUESTED_LANGUAGES.get(to_code, to_code)
    issues_bullet = "\n".join(f"- {iss}" for iss in qa_issues)

    prompt = (
        f"You are a localization QA editor fixing a translation from {src_name} to {tgt_name}.\n"
        f"SOURCE:\n{source_text}\n\n"
        f"CURRENT TRANSLATION (HAS QA ERRORS):\n{bad_translation}\n\n"
        f"EXACT QA ERRORS TO FIX:\n{issues_bullet}\n\n"
        f"RULES:\n"
        f"1. Fix EVERY listed QA error.\n"
        f"2. Keep all placeholders ({{var}}, %s, %d, `code`, URLs, emails) EXACTLY unchanged.\n"
        f"3. Output ONLY the corrected translated text — no explanations or quotes."
    )

    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.0},
    }).encode("utf-8")

    url = f"{base_url.rstrip('/')}/api/generate"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
        edited = (payload.get("response") or "").strip()
        if not edited:
            raise RuntimeError(f"Ollama post-edit '{model}' returned an empty response.")
        return edited


def get_preferred_model(models: List[str]) -> Optional[str]:
    """Selects the strongest multilingual local model if multiple are installed."""
    if not models:
        return None
    preferred_prefixes = ("qwen2.5", "qwen3", "gemma3", "gemma2", "llama3", "mistral", "aya")
    for prefix in preferred_prefixes:
        for name in models:
            if name.lower().startswith(prefix):
                return name
    return models[0]
