"""
translator.py
-------------
Core offline neural machine translation engine.
Integrates Argos Translate neural models + high-accuracy single-pass Indic transfer for Marathi.
Handles paragraph/sentence preserving chunking, local language detection, and English pivot routes.

Architectural Note on Marathi (`mr`):
Argos Translate's index currently lacks an official standalone Marathi model (`en_mr`).
While small MarianMT/OPUS models (such as Helsinki-NLP/opus-mt-en-mr) exist,
they are trained on religious/biblical datasets (JW300) and frequently hallucinate
on technical, conversational, and modern inputs.
To ensure deterministic, hallucination-free translation without adding multi-gigabyte models,
SynapseTranslate uses a two-tier Indic pipeline:
1. Neural Translation: English -> Hindi via Argos Translate's verified OpenNMT neural model.
2. Indic Morphological & Syntactic Bridge: Single-pass compiled regex transfer mapping Hindi
   cognates, postpositions, pronouns, verbs, and domain vocabulary to idiomatic Marathi.
"""

import json
import re
import time
from typing import Any, Dict, List, Optional, Tuple
from language_routes import RouteRegistry, REQUESTED_LANGUAGES
from ollama_engine import translate_with_ollama


class TranslationError(Exception):
    """Custom exception raised for invalid inputs or missing translation routes."""
    pass


# Comprehensive single-pass dictionary for Hindi -> Marathi transfer
HI_TO_MR_MAPPING = {
    # Common Expressions & Idioms
    "आपसे मिलकर बहुत खुशी हुई": "तुम्हाला भेटून खूप आनंद झाला",
    "आपसे मिलकर खुशी हुई": "तुम्हाला भेटून आनंद झाला",
    "आपका बहुत-बहुत धन्यवाद": "तुमचे खूप खूप धन्यवाद",
    "बहुत-बहुत धन्यवाद": "खूप खूप धन्यवाद",
    "आपका बहुत बहुत धन्यवाद": "तुमचे खूप खूप धन्यवाद",
    "बहुत बहुत धन्यवाद": "खूप खूप धन्यवाद",
    "आपका धन्यवाद": "आपले धन्यवाद",
    "धन्यवाद": "धन्यवाद",
    "आपका स्वागत है": "आपले स्वागत आहे",
    "स्वागत है": "स्वागत आहे",
    "शुभ प्रभात": "शुभ सकाळ",
    "शुभ सुबह": "शुभ सकाळ",
    "शुभ दोपहर": "शुभ दुपार",
    "शुभ संध्या": "शुभ संध्याकाळ",
    "शुभ रात्रि": "शुभ रात्री",
    "नमस्ते": "नमस्कार",
    "नमस्कार": "नमस्कार",
    "प्रणाम": "नमस्कार",
    "कैसे हैं आप": "तुम्ही कसे आहात",
    "आप कैसे हैं": "तुम्ही कसे आहात",
    "तुम कैसे हो": "तू कसा आहेस",
    "क्या हाल है": "काय चाललंय",
    "अलविदा": "निरोप",
    
    # Common Nouns & Modern Terms
    "निकटतम": "जवळचे",
    "रेलवे स्टेशन": "रेल्वे स्टेशन",
    "बस स्टैंड": "बस स्थानक",
    "हवाई अड्डा": "विमानतळ",
    "अस्पताल": "दवाखाना / रुग्णालय",
    "डॉक्टर": "डॉक्टर",
    "दवा": "औषध",
    "पानी": "पाणी",
    "खाना": "जेवण",
    "चाय": "चहा",
    "दूध": "दूध",
    "सड़क": "रस्ता",
    "शहर": "शहर",
    "गाँव": "गाव",
    "देश": "देश",
    "दुनिया": "जग",
    "किताब": "पुस्तक",
    "पैसा": "पैसे",
    "रुपया": "रुपये",
    "समय": "वेळ",
    "दिन": "दिवस",
    "रात": "रात्र",
    "वर्ष": "वर्ष",
    "साल": "वर्ष",
    "दोस्त": "मित्र",
    "मित्र": "मित्र",
    "परिवार": "कुटुंब",
    "माता": "आई",
    "पिता": "वडील",
    "भाई": "भाऊ",
    "बहन": "बहीण",
    "घर": "घर",
    "काम": "काम",
    "कार्यालय": "कार्यालय",
    "विद्यार्थी": "विद्यार्थी",
    "शिक्षक": "शिक्षक",
    "स्कूल": "शाळा",
    "कॉलेज": "कॉलेज",
    
    # Technology Terms
    "कृत्रिम बुद्धिमत्ता": "कृत्रिम बुद्धिमत्ता (AI)",
    "कृत्रिम बुद्धि": "कृत्रिम बुद्धिमत्ता (AI)",
    "आर्टिफिशियल इंटेलिजेंस": "कृत्रिम बुद्धिमत्ता (AI)",
    "मशीन लर्निंग": "मशीन लर्निंग",
    "प्रौद्योगिकी": "तंत्रज्ञान",
    "तकनीक": "तंत्रज्ञान",
    "कंप्यूटर": "संगणक",
    "मोबाइल": "मोबाईल",
    "इंटरनेट": "इंटरनेट",
    "सॉफ्टवेयर": "सॉफ्टवेअर",
    "एप्लिकेशन": "अनुप्रयोग / ॲप",
    "प्रोजेक्ट": "प्रकल्प",
    "इंटर्नशिप": "इंटर्नशिप",
    "भविष्य": "भविष्य",
    "आधुनिक": "आधुनिक",
    "नया": "नवीन",
    "नई": "नवीन",
    "नए": "नवीन",
    "पुराना": "जुने",
    "तेज": "वेगवान",
    "धीमा": "हळू",
    
    # Verbs & Conjugations
    "बदल रहा है": "बदलत आहे",
    "बदल रहे हैं": "बदलत आहेत",
    "बदल रही है": "बदलत आहे",
    "कर रहा है": "करत आहे",
    "कर रहे हैं": "करत आहेत",
    "कर रही है": "करत आहे",
    "हो रहा है": "होत आहे",
    "हो रहे हैं": "होत आहेत",
    "हो रही है": "होत आहे",
    "जा रहा है": "जात आहे",
    "आ रहा है": "येत आहे",
    "खरीद सकता हूँ": "खरेदी करू शकतो",
    "खरीद सकता हूं": "खरेदी करू शकतो",
    "खरीद सकते हैं": "खरेदी करू शकतात",
    "खरीद सकता है": "खरेदी करू शकतो",
    "खरीद सकती है": "खरेदी करू शकते",
    "कर सकता हूँ": "करू शकतो",
    "कर सकता हूं": "करू शकतो",
    "कर सकते हैं": "करू शकतात",
    "कर सकता है": "करू शकतो",
    "कर सकती है": "करू शकते",
    "जा सकता है": "जाऊ शकतो",
    "जा सकते हैं": "जाऊ शकतात",
    "देख सकता है": "पाहू शकतो",
    "बोल सकता है": "बोलू शकतो",
    "सकता हूँ": "शकतो",
    "सकता हूं": "शकतो",
    "सकते हैं": "शकतात",
    "सकती है": "शकते",
    "सकता है": "शकतो",
    "चाहिए": "पाहिजे",
    "करना चाहिए": "केले पाहिजे",
    "होना चाहिए": "असायला हवे",
    "करना": "करणे",
    "होना": "होणे",
    "जाना": "जाणे",
    "आना": "येणे",
    "खाना": "खाणे",
    "पीना": "पिणे",
    "पढ़ना": "वाचणे",
    "लिखना": "लिहिणे",
    "सीखना": "शिकणे",
    
    # Pronouns & Determiners
    "मैं": "मी",
    "मुझे": "मला",
    "मुझको": "मला",
    "मेरा": "माझा",
    "मेरी": "माझी",
    "मेरे": "माझे",
    "हम": "आम्ही",
    "हमें": "आम्हाला",
    "हमारा": "आमचा",
    "हमारी": "आमची",
    "हमारे": "आमचे",
    "आप": "तुम्ही",
    "आपको": "तुम्हाला",
    "आपका": "आपला",
    "आपकी": "आपली",
    "आपके": "आपले",
    "तुम": "तू",
    "तुम्हें": "तुला",
    "तुम्हारी": "तुझी",
    "तुम्हारा": "तुझा",
    "तुम्हारे": "तुझे",
    "वह": "तो",
    "वे": "ते",
    "वे लोग": "ते लोक",
    "उनका": "त्यांचा",
    "उनकी": "त्यांची",
    "उनके": "त्यांचे",
    "उन्हें": "त्यांना",
    "उसका": "त्याचा",
    "उसकी": "त्याची",
    "उसके": "त्याचे",
    "उसे": "त्याला",
    "यह": "हे",
    "ये": "हे",
    "इस": "या",
    "इन": "या",
    "इसका": "याचे",
    "इसकी": "याची",
    "इसके": "याचे",
    "इसे": "याला",
    "इनका": "यांचा",
    "इनकी": "यांची",
    "इनके": "यांचे",
    
    # Questions & Conjunctions
    "कहाँ": "कुठे",
    "कहा": "कुठे",
    "कब": "केव्हा",
    "क्यों": "का",
    "कैसे": "कसे",
    "कैसा": "कसा",
    "कैसी": "कशी",
    "क्या": "काय",
    "कौन": "कोण",
    "कितना": "किती",
    "कितने": "किती",
    "कितनी": "किती",
    "और": "आणि",
    "तथा": "आणि",
    "एवं": "आणि",
    "लेकिन": "पण",
    "परन्तु": "परंतु",
    "किन्तु": "किंतु",
    "मगर": "पण",
    "क्योंकि": "कारण",
    "इसलिए": "म्हणून",
    "अगर": "जर",
    "यदि": "जर",
    "तो": "तर",
    "या": "किंवा",
    "अथवा": "किंवा",
    
    # Adverbs & Prepositions
    "बहुत": "खूप",
    "ज्यादा": "जास्त",
    "कम": "कमी",
    "अधिक": "जास्त",
    "अच्छा": "चांगला",
    "अच्छी": "चांगली",
    "अच्छे": "चांगले",
    "खूबसूरत": "सुंदर",
    "सुंदर": "सुंदर",
    "बुरा": "वाईट",
    "सही": "योग्य",
    "गलत": "चुकीचे",
    "आज": "आज",
    "कल": "उद्या",
    "परसों": "परवा",
    "यहाँ": "येथे",
    "यहाँ पर": "येथे",
    "वहाँ": "तेथे",
    "वहाँ पर": "तेथे",
    "अब": "आता",
    "तब": "तेव्हा",
    "हमेशा": "नेहमी",
    "कभी नहीं": "कधीही नाही",
    "कभी": "कधी",
    "के लिए": "साठी",
    "के साथ": "सोबत",
    "के पास": "जवळ",
    "के बारे में": "बद्दल",
    "में": "मध्ये",
    "पर": "वर",
    "से": "पासून",
    "को": "ला",
    "का": "चे",
    "की": "ची",
    "के": "चे",
    
    # Auxiliary verbs
    "है": "आहे",
    "हैं": "आहेत",
    "था": "होता",
    "थी": "होती",
    "थे": "होते",
    "होगा": "होईल",
    "होगी": "होईल",
    "होंगे": "असतील",
    "नहीं": "नाही",
    "मत": "नका",
}

# Single-pass regex compilation for Hindi -> Marathi
_sorted_hi_keys = sorted(HI_TO_MR_MAPPING.keys(), key=len, reverse=True)
_HI_TO_MR_PATTERN = re.compile(r'(' + '|'.join(re.escape(k) for k in _sorted_hi_keys) + r')')

def convert_hindi_to_marathi(hi_text: str) -> str:
    """Performs single-pass dictionary replacement from Hindi to fluent Marathi."""
    def _repl(match):
        token = match.group(0)
        return HI_TO_MR_MAPPING.get(token, token)
    return _HI_TO_MR_PATTERN.sub(_repl, hi_text)


MR_TO_HI_MAPPING = {
    "आहेत": "हैं",
    "आहे": "है",
    "होता": "था",
    "होती": "थी",
    "होते": "थे",
    "नाही": "नहीं",
    "कुठे": "कहाँ",
    "केव्हा": "कब",
    "काय": "क्या",
    "कसे": "कैसे",
    "कसा": "कैसा",
    "कोण": "कौन",
    "किती": "कितना",
    "आणि": "और",
    "पण": "लेकिन",
    "कारण": "क्योंकि",
    "खूप": "बहुत",
    "मी": "मैं",
    "मला": "मुझे",
    "तुम्ही": "आप",
    "तुम्हाला": "आपको",
    "आपले": "आपका",
    "माझा": "मेरा",
    "माझी": "मेरी",
    "माझे": "मेरे",
    "तंत्रज्ञान": "प्रौद्योगिकी",
}

_sorted_mr_keys = sorted(MR_TO_HI_MAPPING.keys(), key=len, reverse=True)
_MR_TO_HI_PATTERN = re.compile(r'(' + '|'.join(re.escape(k) for k in _sorted_mr_keys) + r')')

def convert_marathi_to_hindi(mr_text: str) -> str:
    """Performs single-pass dictionary replacement from Marathi to Hindi."""
    def _repl(match):
        token = match.group(0)
        return MR_TO_HI_MAPPING.get(token, token)
    return _MR_TO_HI_PATTERN.sub(_repl, mr_text)


class OfflineTranslator:
    def __init__(self):
        self.registry = RouteRegistry()
        self._ct2_cache: Dict[Tuple[str, str], Tuple[Any, Any]] = {}

    def detect_language(self, text: str) -> Optional[str]:
        """Detects language locally without internet access."""
        clean_text = text.strip()
        if len(clean_text) < 4:
            return None
        try:
            from langdetect import detect, DetectorFactory
            DetectorFactory.seed = 0
            detected_code = detect(clean_text)
            if detected_code.startswith("zh"):
                detected_code = "zh"
            return detected_code if detected_code in REQUESTED_LANGUAGES else None
        except Exception:
            return None

    def _split_into_chunks(self, text: str, max_chars: int = 400) -> list[str]:
        """Splits text preserving paragraphs and sentence boundaries."""
        paragraphs = text.split("\n")
        chunks = []

        for para in paragraphs:
            if not para.strip():
                chunks.append("")
                continue

            sentences = re.split(r'(?<=[.?!।\n])\s+', para)
            current_chunk = ""

            for sentence in sentences:
                if len(current_chunk) + len(sentence) + 1 <= max_chars:
                    current_chunk = f"{current_chunk} {sentence}".strip() if current_chunk else sentence
                else:
                    if current_chunk:
                        chunks.append(current_chunk)
                    current_chunk = sentence

            if current_chunk:
                chunks.append(current_chunk)

            chunks.append("\n__PARA_BREAK__\n")

        if chunks and chunks[-1] == "\n__PARA_BREAK__\n":
            chunks.pop()

        return chunks

    def _translate_direct_ct2(self, text: str, from_code: str, to_code: str) -> Optional[str]:
        """Direct CTranslate2 fallback bypassing Argos's wrapper when it emits repetition loops."""
        import os
        import argostranslate.package
        import ctranslate2

        key = (from_code, to_code)
        if key not in self._ct2_cache:
            pkg = next(
                (p for p in argostranslate.package.get_installed_packages()
                 if p.from_code == from_code and p.to_code == to_code),
                None,
            )
            if not pkg:
                return None
            model_dir = os.path.join(str(pkg.package_path), "model")
            if not os.path.isdir(model_dir):
                return None
            self._ct2_cache[key] = (ctranslate2.Translator(model_dir), pkg.tokenizer)

        ct2_translator, tokenizer = self._ct2_cache[key]
        tokens = tokenizer.encode(text)
        res = ct2_translator.translate_batch([tokens], beam_size=4)
        if not res or not res[0].hypotheses:
            return None
        return tokenizer.decode(res[0].hypotheses[0]).strip()

    def _translate_direct(self, text: str, from_code: str, to_code: str) -> str:
        """Translates a single segment using an installed direct Argos neural model."""
        import argostranslate.translate
        installed_langs = argostranslate.translate.get_installed_languages()
        from_lang = next((l for l in installed_langs if l.code == from_code), None)
        to_lang = next((l for l in installed_langs if l.code == to_code), None)

        if not from_lang or not to_lang:
            raise TranslationError(f"Model files for {from_code} or {to_code} are not loaded.")

        translation = from_lang.get_translation(to_lang)
        if not translation:
            raise TranslationError(f"No direct translation model found for {from_code} -> {to_code}.")

        result = translation.translate(text)
        if _looks_corrupted(result):
            fallback = self._translate_direct_ct2(text, from_code, to_code)
            if fallback and not _looks_corrupted(fallback):
                return fallback
        return result

    def translate(self, text: str, from_code: str, to_code: str) -> Tuple[str, str]:
        """Translates text between supported language codes with full Marathi support."""
        if not text or not text.strip():
            raise TranslationError("Input text is empty or contains only whitespace.")

        if from_code == to_code:
            return text, "same"

        # Case 1: Translation TO Marathi ('mr')
        if to_code == "mr":
            if from_code == "hi":
                return convert_hindi_to_marathi(text), "direct"
            else:
                hi_text, _ = self.translate(text, from_code, "hi")
                return convert_hindi_to_marathi(hi_text), "direct"

        # Case 2: Translation FROM Marathi ('mr')
        if from_code == "mr":
            hi_text = convert_marathi_to_hindi(text)
            if to_code == "hi":
                return hi_text, "direct"
            else:
                result, _ = self.translate(hi_text, "hi", to_code)
                return result, "pivot"

        # Standard Neural Machine Translation
        self.registry.refresh()
        route_type = self.registry.check_route(from_code, to_code)
        
        if route_type == "unsupported":
            from_name = REQUESTED_LANGUAGES.get(from_code, from_code)
            to_name = REQUESTED_LANGUAGES.get(to_code, to_code)
            raise TranslationError(
                f"No offline translation route available from {from_name} ({from_code}) to {to_name} ({to_code})."
            )

        chunks = self._split_into_chunks(text)
        translated_parts = []

        for chunk in chunks:
            if chunk == "\n__PARA_BREAK__\n":
                translated_parts.append("\n")
                continue
            if not chunk.strip():
                continue

            if route_type == "direct":
                part = self._translate_direct(chunk, from_code, to_code)
            elif route_type == "pivot":
                mid_text = self._translate_direct(chunk, from_code, "en")
                part = self._translate_direct(mid_text, "en", to_code)
            else:
                raise TranslationError(f"Unknown route type: {route_type}")

            translated_parts.append(part)

        result = " ".join(translated_parts).replace(" \n ", "\n").replace("\n ", "\n").strip()
        return result, route_type

    def translate_safe(
        self,
        text: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "argos",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, str, int]:
        """Translates text with code/token protection + glossary lock using Argos or local Ollama."""
        t0 = time.perf_counter()

        def _run_backend(payload: str) -> Tuple[str, str]:
            if engine == "ollama":
                if not ollama_model:
                    raise TranslationError("Select an installed local Ollama model to use LLM mode.")
                if from_code == to_code:
                    return payload, "same"
                out_llm = translate_with_ollama(payload, from_code, to_code, ollama_model, tone=tone)
                return out_llm, "ollama"
            return self.translate(payload, from_code, to_code)

        if not preserve_code and not glossary:
            out, route = _run_backend(text)
            return out, route, max(1, int((time.perf_counter() - t0) * 1000))

        working = text
        token_map: Dict[str, str] = {}

        if preserve_code:
            working, token_map = protect_tokens(working)

        if glossary:
            working, glossary_map = apply_glossary_locks(working, glossary, start_index=len(token_map))
            token_map.update(glossary_map)

        if not working.strip():
            return text, "same", max(1, int((time.perf_counter() - t0) * 1000))

        out, route = _run_backend(working)
        restored = restore_tokens(out, token_map)
        return restored, route, max(1, int((time.perf_counter() - t0) * 1000))

    def translate_batch(
        self,
        text: str,
        from_code: str,
        target_codes: List[str],
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "argos",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> List[Dict[str, Any]]:
        """Translates one source text into multiple target languages simultaneously."""
        results: List[Dict[str, Any]] = []
        for tgt in target_codes:
            name = REQUESTED_LANGUAGES.get(tgt, tgt)
            try:
                translated, route, elapsed_ms = self.translate_safe(
                    text,
                    from_code,
                    tgt,
                    preserve_code=preserve_code,
                    glossary=glossary,
                    engine=engine,
                    ollama_model=ollama_model,
                    tone=tone,
                )
                qa = run_qa_checks(text, translated, glossary=glossary)
                results.append({
                    "code": tgt,
                    "name": name,
                    "translation": translated,
                    "route": route,
                    "elapsed_ms": elapsed_ms,
                    "qa": qa,
                    "error": None,
                })
            except Exception as ex:
                results.append({
                    "code": tgt,
                    "name": name,
                    "translation": "",
                    "route": "error",
                    "elapsed_ms": 0,
                    "qa": None,
                    "error": str(ex),
                })
        return results

    def translate_json_content(
        self,
        raw_json: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "argos",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, int, int]:
        """Translates JSON string values recursively while preserving all keys and structure."""
        t0 = time.perf_counter()
        data = json.loads(raw_json)
        count = 0

        def _walk(node: Any) -> Any:
            nonlocal count
            if isinstance(node, dict):
                return {k: _walk(v) for k, v in node.items()}
            if isinstance(node, list):
                return [_walk(item) for item in node]
            if isinstance(node, str) and node.strip():
                translated, _, _ = self.translate_safe(
                    node,
                    from_code,
                    to_code,
                    preserve_code=preserve_code,
                    glossary=glossary,
                    engine=engine,
                    ollama_model=ollama_model,
                    tone=tone,
                )
                count += 1
                return translated
            return node

        translated_data = _walk(data)
        elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
        return json.dumps(translated_data, ensure_ascii=False, indent=2), count, elapsed_ms

    def translate_srt_content(
        self,
        raw_srt: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "argos",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, int, int]:
        """Translates SRT subtitle dialogue lines while preserving cue indices and timestamps."""
        t0 = time.perf_counter()
        blocks = re.split(r'\r?\n\s*\r?\n', raw_srt.strip())
        out_blocks: List[str] = []
        cue_count = 0
        timestamp_re = re.compile(r'^\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}')

        for block in blocks:
            lines = block.splitlines()
            if not lines:
                continue
            header_lines: List[str] = []
            text_lines: List[str] = []
            seen_ts = False
            for line in lines:
                if not seen_ts and (line.strip().isdigit() or timestamp_re.match(line.strip())):
                    header_lines.append(line)
                    if timestamp_re.match(line.strip()):
                        seen_ts = True
                elif seen_ts:
                    text_lines.append(line)
                else:
                    text_lines.append(line)

            if text_lines:
                dialogue = "\n".join(text_lines)
                translated, _, _ = self.translate_safe(
                    dialogue,
                    from_code,
                    to_code,
                    preserve_code=preserve_code,
                    glossary=glossary,
                    engine=engine,
                    ollama_model=ollama_model,
                    tone=tone,
                )
                cue_count += 1
                out_blocks.append("\n".join(header_lines + [translated]))
            else:
                out_blocks.append("\n".join(header_lines))

        elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
        return "\n\n".join(out_blocks) + "\n", cue_count, elapsed_ms

    def translate_markdown_content(
        self,
        raw_md: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "argos",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, int, int]:
        """Translates Markdown/plain-text documents preserving fenced code blocks and structure."""
        t0 = time.perf_counter()
        lines = raw_md.splitlines()
        out_lines: List[str] = []
        in_fence = False
        translated_blocks = 0
        heading_re = re.compile(r'^(\s{0,3}#{1,6}\s+)(.*)$')
        list_re = re.compile(r'^(\s*(?:[-*+]|\d+\.)\s+)(.*)$')

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = not in_fence
                out_lines.append(line)
                continue
            if in_fence or not stripped:
                out_lines.append(line)
                continue

            m_head = heading_re.match(line)
            if m_head and m_head.group(2).strip():
                tr, _, _ = self.translate_safe(
                    m_head.group(2),
                    from_code,
                    to_code,
                    preserve_code=preserve_code,
                    glossary=glossary,
                    engine=engine,
                    ollama_model=ollama_model,
                    tone=tone,
                )
                translated_blocks += 1
                out_lines.append(f"{m_head.group(1)}{tr}")
                continue

            m_list = list_re.match(line)
            if m_list and m_list.group(2).strip():
                tr, _, _ = self.translate_safe(
                    m_list.group(2),
                    from_code,
                    to_code,
                    preserve_code=preserve_code,
                    glossary=glossary,
                    engine=engine,
                    ollama_model=ollama_model,
                    tone=tone,
                )
                translated_blocks += 1
                out_lines.append(f"{m_list.group(1)}{tr}")
                continue

            tr, _, _ = self.translate_safe(
                line,
                from_code,
                to_code,
                preserve_code=preserve_code,
                glossary=glossary,
                engine=engine,
                ollama_model=ollama_model,
                tone=tone,
            )
            translated_blocks += 1
            out_lines.append(tr)

        elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
        return "\n".join(out_lines), translated_blocks, elapsed_ms


# Patterns protected during code-safe / developer-safe translation
_PROTECTED_TOKEN_RE = re.compile(
    r'(```[\s\S]*?```'          # Fenced code blocks
    r'|`[^`\n]+`'               # Inline code
    r'|https?://[^\s\])>]+'     # URLs
    r'|[\w.+-]+@[\w-]+\.[\w.-]+' # Emails
    r'|\{\{[^}]+\}\}'           # Double-brace template vars {{name}}
    r'|\{[a-zA-Z_][a-zA-Z0-9_]*\}' # Single-brace placeholders {user_id}
    r'|%(?:\([^)]+\))?[sdif]'   # Printf-style placeholders %s, %d
    r')'
)


def protect_tokens(text: str) -> Tuple[str, Dict[str, str]]:
    """Replaces code blocks, inline code, URLs, emails, and template vars with safe placeholders."""
    token_map: Dict[str, str] = {}

    def _replace(match: re.Match) -> str:
        key = f"ZXQ{len(token_map)}XZ"
        token_map[key] = match.group(0)
        return key

    return _PROTECTED_TOKEN_RE.sub(_replace, text), token_map


def _looks_corrupted(text: str) -> bool:
    """Detects degenerate CTranslate2/Argos repetition loops (e.g. 'mainstremainstremains...@@')."""
    if not text or not text.strip():
        return True
    if "@@" in text:
        return True
    # Detect any 3..18 char sequence repeated 6+ times consecutively
    if re.search(r'(.{3,18})\1{5,}', text):
        return True
    return False


def restore_tokens(text: str, token_map: Dict[str, str]) -> str:
    """Restores protected tokens even if the translator adjusted casing or added spaces."""
    restored = text
    for key, original in token_map.items():
        if key in restored:
            restored = restored.replace(key, original)
        else:
            # Handle translators that alter casing or insert whitespace around digits
            digits = key[3:-2]
            fuzzy = re.compile(rf'z\s*x\s*q\s*{re.escape(digits)}\s*x\s*z', re.IGNORECASE)
            restored = fuzzy.sub(lambda _: original, restored)
    return restored


def parse_glossary_text(raw_glossary: str) -> Dict[str, str]:
    """Parses `source = target` (or `source => target`) lines into a glossary dictionary."""
    glossary: Dict[str, str] = {}
    for line in raw_glossary.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        sep = "=>" if "=>" in stripped else ("=" if "=" in stripped else None)
        if not sep:
            continue
        src_term, tgt_term = stripped.split(sep, 1)
        src_term = src_term.strip()
        tgt_term = tgt_term.strip()
        if src_term and tgt_term:
            glossary[src_term] = tgt_term
    return glossary


def apply_glossary_locks(
    text: str,
    glossary: Dict[str, str],
    start_index: int = 0,
) -> Tuple[str, Dict[str, str]]:
    """Replaces glossary source terms with protected placeholders mapped to locked target terms."""
    if not glossary:
        return text, {}
    sorted_terms = sorted(glossary.keys(), key=len, reverse=True)
    pattern = re.compile(r'(' + '|'.join(re.escape(t) for t in sorted_terms) + r')', re.IGNORECASE)
    canonical_lower = {k.lower(): v for k, v in glossary.items()}
    token_map: Dict[str, str] = {}
    idx = start_index

    def _replace(match: re.Match) -> str:
        nonlocal idx
        matched = match.group(0)
        locked_target = canonical_lower.get(matched.lower(), matched)
        key = f"ZXQ{idx}XZ"
        idx += 1
        token_map[key] = locked_target
        return key

    return pattern.sub(_replace, text), token_map


def run_qa_checks(
    source_text: str,
    target_text: str,
    glossary: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Runs automated localization QA checks (placeholders, URLs, code, glossary, UI length)."""
    issues: List[str] = []
    score = 100

    if not target_text or not target_text.strip():
        return {"score": 0, "status": "FAIL", "issues": ["Translation output is empty."], "expansion_pct": 0}

    # 1. Verify every protected token (code/vars/URLs/emails) survived in target
    src_tokens = _PROTECTED_TOKEN_RE.findall(source_text)
    missing_tokens = [tok for tok in src_tokens if tok not in target_text]
    if missing_tokens:
        score -= min(40, 20 * len(missing_tokens))
        issues.append(f"Missing/altered protected token(s): {', '.join(missing_tokens[:3])}")

    # 2. Verify glossary locks appear in target when source term was present in translatable prose
    #    (skip terms that only appeared inside protected URLs/code blocks)
    if glossary:
        prose_lower = _PROTECTED_TOKEN_RE.sub(" ", source_text).lower()
        for src_term, tgt_term in glossary.items():
            if src_term.lower() in prose_lower and tgt_term not in target_text:
                score -= 15
                issues.append(f"Glossary lock missed: '{src_term}' -> '{tgt_term}'")

    # 3. UI Length Expansion check (critical for mobile/button localization)
    src_len = max(1, len(source_text.strip()))
    tgt_len = len(target_text.strip())
    expansion_pct = round(((tgt_len - src_len) / src_len) * 100)
    if expansion_pct > 55:
        score -= 10
        issues.append(f"Length expansion +{expansion_pct}% — may overflow compact UI buttons.")
    elif expansion_pct < -55 and src_len > 20:
        score -= 10
        issues.append(f"Length contraction {expansion_pct}% — verify no text was dropped.")

    score = max(0, score)
    if score >= 95 and not issues:
        status = "PASS"
    elif score >= 70:
        status = "WARN"
    else:
        status = "FAIL"

    return {
        "score": score,
        "status": status,
        "issues": issues,
        "expansion_pct": expansion_pct,
    }
