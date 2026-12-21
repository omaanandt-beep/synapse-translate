"""
engines/nllb.py
---------------
Optional ungated neural translation engine powered by Meta's
``facebook/nllb-200-distilled-600M`` (~2.4 GB, CC-BY-NC-4.0, ungated).

Supports high-quality direct neural translation for Marathi (``mar_Deva``),
Hindi (``hin_Deva``), English (``eng_Latn``), and other languages in the
SynapseTranslate inventory without requiring a Hugging Face token.

Once downloaded once to the local Hugging Face cache, runs 100% offline.
Note: CC-BY-NC-4.0 license applies to model weights (non-commercial use).
"""

import os
from typing import Dict, Optional, Tuple

from engines.base import TranslationEngine, TranslationError, TranslationResult

MODEL_ID_NLLB = "facebook/nllb-200-distilled-600M"

# ISO 639-1 -> NLLB-200 FLORES script tags
NLLB_LANG_TAGS: Dict[str, str] = {
    "en": "eng_Latn",
    "hi": "hin_Deva",
    "mr": "mar_Deva",
    "es": "spa_Latn",
    "fr": "fra_Latn",
    "de": "deu_Latn",
    "it": "ita_Latn",
    "pt": "por_Latn",
    "ru": "rus_Cyrl",
    "ar": "arb_Arab",
    "zh": "zho_Hans",
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "bn": "ben_Beng",
    "ur": "urd_Arab",
    "tr": "tur_Latn",
}


class NLLBEngine(TranslationEngine):
    """Local ungated NLLB-200-distilled-600M backend for direct neural Marathi/Indic translation."""

    name: str = "nllb"

    def __init__(self, model_id: str = MODEL_ID_NLLB) -> None:
        self.model_id = model_id
        self._tokenizer = None
        self._model = None

    def _is_cached_locally(self) -> bool:
        """Checks whether NLLB weights are already cached locally."""
        hf_home = os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface")
        folder_name = f"models--{self.model_id.replace('/', '--')}"
        return os.path.isdir(os.path.join(hf_home, "hub", folder_name))

    def _has_deps(self) -> bool:
        try:
            import torch  # noqa: F401
            import transformers  # noqa: F401
            return True
        except ImportError:
            return False

    def is_available(self, from_code: str, to_code: str) -> bool:
        """Returns True when torch/transformers are installed and both languages are mapped."""
        if from_code not in NLLB_LANG_TAGS or to_code not in NLLB_LANG_TAGS:
            return False
        if not self._has_deps():
            return False
        return self._is_cached_locally()

    def _load(self) -> Tuple[object, object]:
        """Lazily loads NLLB tokenizer and seq2seq model."""
        if self._model is not None and self._tokenizer is not None:
            return self._tokenizer, self._model

        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        except ImportError as ex:
            raise TranslationError(
                'NLLB requires the [marathi] extra: pip install -e ".[marathi]"'
            ) from ex

        local_only = self._is_cached_locally()
        self._tokenizer = AutoTokenizer.from_pretrained(
            self.model_id,
            local_files_only=local_only,
        )
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            self.model_id,
            local_files_only=local_only,
        )
        if torch.cuda.is_available():
            self._model = self._model.to("cuda")
        self._model.eval()
        return self._tokenizer, self._model

    def translate(
        self,
        text: str,
        from_code: str,
        to_code: str,
        *,
        tone: str = "Neutral",
        model: Optional[str] = None,
    ) -> TranslationResult:
        """Translates text directly via NLLB-200-distilled-600M."""
        if not text or not text.strip():
            raise TranslationError("Input text is empty or contains only whitespace.")
        if from_code == to_code:
            return TranslationResult(text=text, engine=self.name, route="same")
        if from_code not in NLLB_LANG_TAGS or to_code not in NLLB_LANG_TAGS:
            raise TranslationError(f"NLLB does not support {from_code} -> {to_code}.")

        import torch

        tokenizer, seq2seq = self._load()
        tokenizer.src_lang = NLLB_LANG_TAGS[from_code]
        tgt_lang_id = tokenizer.convert_tokens_to_ids(NLLB_LANG_TAGS[to_code])

        inputs = tokenizer(text.strip(), return_tensors="pt", truncation=True, max_length=512)
        if torch.cuda.is_available():
            inputs = {k: v.to("cuda") for k, v in inputs.items()}

        with torch.no_grad():
            generated = seq2seq.generate(
                **inputs,
                forced_bos_token_id=tgt_lang_id,
                num_beams=4,
                max_length=256,
            )

        decoded = tokenizer.batch_decode(generated, skip_special_tokens=True)[0].strip()
        return TranslationResult(
            text=decoded,
            engine=self.name,
            route="direct",
            confidence="neural-nllb",
        )
