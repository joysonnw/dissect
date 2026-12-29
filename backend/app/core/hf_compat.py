"""
Hugging Face Transformers and Tokenizers compatibility layer.
Resolves compatibility between transformers >= 5.x and tokenizers >= 0.22.x
where AddedToken dictionary structures in tokenizer_config.json require explicit AddedToken typing.
"""

from typing import Union, List, Any


def apply_hf_compatibility():
    """Applies monkey patches for HuggingFace transformers/tokenizers compatibility."""
    try:
        from transformers.tokenization_utils_base import AddedToken
        import transformers.tokenization_utils_tokenizers as tut

        if getattr(tut.PreTrainedTokenizerFast, "_dissect_compat_patched", False):
            return

        orig_add_tokens = tut.PreTrainedTokenizerFast.add_tokens

        def safe_add_tokens(self, new_tokens, special_tokens=False):
            if new_tokens is None:
                return 0
            cleaned = []
            for t in new_tokens:
                if isinstance(t, dict):
                    content = t.get("content", "")
                    cleaned.append(
                        AddedToken(
                            content,
                            special=t.get("special", special_tokens),
                            lstrip=t.get("lstrip", False),
                            rstrip=t.get("rstrip", False),
                            normalized=t.get("normalized", False),
                        )
                    )
                elif isinstance(t, (str, AddedToken)):
                    cleaned.append(t)
            return orig_add_tokens(self, cleaned, special_tokens=special_tokens)

        tut.PreTrainedTokenizerFast.add_tokens = safe_add_tokens
        tut.PreTrainedTokenizerFast._dissect_compat_patched = True

    except Exception:
        pass


apply_hf_compatibility()
