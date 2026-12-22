"""
engines/indictrans2.py
----------------------
Optional IndicTrans2 neural translation engine (part of the ``[marathi]`` extra).
Targets ``ai4bharat/indictrans2-en-indic-dist-200M`` (~1.1 GB, MIT license, HF gated: auto).

Requires:
    pip install -e ".[marathi]"
    Accept model license on Hugging Face and set ``HF_TOKEN`` (one-time download).

Once cached locally in the Hugging Face cache directory, runs completely offline on CPU/GPU.
"""

import os
import sys
import types
from typing import Dict, Optional, Tuple

from engines.base import TranslationEngine, TranslationError, TranslationResult

MODEL_ID_EN_INDIC = "ai4bharat/indictrans2-en-indic-dist-200M"


def _ensure_transformers_onnx_compat() -> None:
    """Provides minimal stubs for `transformers.onnx` removed in transformers 5.x.

    AI4Bharat's remote `configuration_indictrans.py` imports `OnnxConfig`,
    `OnnxSeq2SeqConfigWithPast`, and `compute_effective_axis_dimension` at module
    load time even when running pure PyTorch inference.
    """
    try:
        import transformers.onnx  # noqa: F401
        return
    except ModuleNotFoundError:
        pass

    onnx_mod = types.ModuleType("transformers.onnx")

    class _StubOnnxConfig:
        def __init__(self, *args, **kwargs) -> None:
            pass

    onnx_mod.OnnxConfig = _StubOnnxConfig
    onnx_mod.OnnxSeq2SeqConfigWithPast = _StubOnnxConfig

    utils_mod = types.ModuleType("transformers.onnx.utils")

    def _compute_effective_axis_dimension(dimension, fixed_dimension=None, num_token_to_add=0):
        return dimension

    utils_mod.compute_effective_axis_dimension = _compute_effective_axis_dimension
    onnx_mod.utils = utils_mod

    sys.modules["transformers.onnx"] = onnx_mod
    sys.modules["transformers.onnx.utils"] = utils_mod


def _ensure_tokenizer_compat() -> None:
    """Patches `PreTrainedTokenizer.__setattr__` for IndicTransTokenizer on transformers 5.x.

    AI4Bharat's remote `IndicTransTokenizer.__init__` assigns `self.unk_token`,
    `self.pad_token`, etc. before calling `super().__init__()`. In transformers 5.x,
    that setter writes into `self._special_tokens_map`, which is not initialized yet.
    """
    from transformers.tokenization_utils_base import PreTrainedTokenizerBase

    if getattr(PreTrainedTokenizerBase, "_synapse_indictrans_patched", False):
        return

    orig_setattr = PreTrainedTokenizerBase.__setattr__

    def _patched_setattr(self, key: str, value) -> None:
        if key in {
            "unk_token",
            "pad_token",
            "eos_token",
            "bos_token",
            "sep_token",
            "cls_token",
            "mask_token",
            "additional_special_tokens",
        } and "_special_tokens_map" not in self.__dict__:
            object.__setattr__(self, "_special_tokens_map", {})
        return orig_setattr(self, key, value)

    PreTrainedTokenizerBase.__setattr__ = _patched_setattr
    PreTrainedTokenizerBase._synapse_indictrans_patched = True


def _ensure_model_compat(model_id: str, token: Optional[str], local_only: bool) -> None:
    """Patches `IndicTransForConditionalGeneration.tie_weights` for transformers 5.x.

    transformers 5.x calls `self.tie_weights(recompute_mapping=False)` inside
    `PreTrainedModel.init_weights()`, while AI4Bharat's remote model class defines
    `def tie_weights(self):` with no extra kwargs.
    """
    from transformers import AutoConfig
    from transformers.dynamic_module_utils import get_class_from_dynamic_module

    cfg = AutoConfig.from_pretrained(
        model_id,
        trust_remote_code=True,
        token=token,
        local_files_only=local_only,
    )
    auto_map = getattr(cfg, "auto_map", {}) or {}
    cls_ref = auto_map.get("AutoModelForSeq2SeqLM")
    if not cls_ref:
        return

    model_cls = get_class_from_dynamic_module(
        cls_ref,
        model_id,
        token=token,
        local_files_only=local_only,
    )
    if getattr(model_cls, "_synapse_tie_weights_patched", False):
        return

    def _patched_tie_weights(self, *args, **kwargs):
        if getattr(self.config, "share_decoder_input_output_embed", False):
            self.lm_head.weight = self.model.decoder.embed_tokens.weight

    model_cls.tie_weights = _patched_tie_weights
    model_cls._synapse_tie_weights_patched = True

# ISO 639-1 -> IndicTrans2 BCP-47 script tags
_INDIC_LANG_TAGS: Dict[str, str] = {
    "en": "eng_Latn",
    "hi": "hin_Deva",
    "mr": "mar_Deva",
    "bn": "ben_Beng",
    "ur": "urd_Arab",
}


class IndicTrans2Engine(TranslationEngine):
    """Local HuggingFace IndicTrans2 backend for high-fidelity Indic translation (en -> hi/mr/bn/ur)."""

    name: str = "indictrans2"

    def __init__(self, model_id: str = MODEL_ID_EN_INDIC) -> None:
        self.model_id = model_id
        self._tokenizer = None
        self._model = None

    def _is_cached_locally(self) -> bool:
        """Checks whether IndicTrans2 model weights exist in the local Hugging Face cache."""
        hf_home = os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface")
        folder_name = f"models--{self.model_id.replace('/', '--')}"
        snapshots_dir = os.path.join(hf_home, "hub", folder_name, "snapshots")
        if not os.path.isdir(snapshots_dir):
            return False
        for _, _, files in os.walk(snapshots_dir):
            if any(f.endswith((".safetensors", ".bin")) for f in files):
                return True
        return False

    def _has_deps(self) -> bool:
        try:
            import torch  # noqa: F401
            import transformers  # noqa: F401
            return True
        except ImportError:
            return False

    def is_available(self, from_code: str, to_code: str) -> bool:
        """Returns True when deps are installed, pair is supported, and weights are cached or HF_TOKEN is set."""
        if from_code != "en" or to_code not in _INDIC_LANG_TAGS or to_code == "en":
            return False
        if not self._has_deps():
            return False
        return self._is_cached_locally() or bool(os.environ.get("HF_TOKEN"))

    def _load(self) -> Tuple[object, object]:
        """Lazily loads IndicTrans2 tokenizer and model into memory."""
        if self._model is not None and self._tokenizer is not None:
            return self._tokenizer, self._model

        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        except ImportError as ex:
            raise TranslationError(
                'IndicTrans2 requires the [marathi] extra: pip install -e ".[marathi]"'
            ) from ex

        _ensure_transformers_onnx_compat()
        _ensure_tokenizer_compat()
        token = os.environ.get("HF_TOKEN")
        local_only = self._is_cached_locally() and not token
        _ensure_model_compat(self.model_id, token=token, local_only=local_only)
        self._tokenizer = AutoTokenizer.from_pretrained(
            self.model_id,
            trust_remote_code=True,
            token=token,
            local_files_only=local_only,
        )
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            self.model_id,
            trust_remote_code=True,
            token=token,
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
        """Translates English text to supported Indic languages via IndicTrans2."""
        if not text or not text.strip():
            raise TranslationError("Input text is empty or contains only whitespace.")
        if from_code != "en" or to_code not in _INDIC_LANG_TAGS or to_code == "en":
            raise TranslationError(
                f"IndicTrans2 en-indic engine does not support {from_code} -> {to_code}."
            )

        import torch

        tokenizer, seq2seq = self._load()
        src_tag = _INDIC_LANG_TAGS[from_code]
        tgt_tag = _INDIC_LANG_TAGS[to_code]
        tagged_input = f"{src_tag} {tgt_tag} {text.strip()}"

        inputs = tokenizer(tagged_input, return_tensors="pt", truncation=True, max_length=512)
        if torch.cuda.is_available():
            inputs = {k: v.to("cuda") for k, v in inputs.items()}

        with torch.no_grad():
            generated = seq2seq.generate(
                **inputs,
                num_beams=5,
                max_length=256,
                use_cache=False,
            )

        decoded = tokenizer.batch_decode(generated, skip_special_tokens=True)[0].strip()
        return TranslationResult(
            text=decoded,
            engine=self.name,
            route="direct",
            confidence="neural-indic",
        )
