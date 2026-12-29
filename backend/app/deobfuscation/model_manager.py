"""
Transformer model manager for DISSECT.
Handles caching, device detection (CUDA/CPU/MPS), tokenization, deterministic beam search,
batch inference, and graceful fallback to the rule-based reconstruction engine.
Strictly isolates baseline inference from AST repair when enable_repair=False.
"""

import ast
import time
try:
    import torch
except ImportError:
    torch = None
from typing import Dict, Any, Optional, List
from pathlib import Path

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger
from backend.app.core.hf_compat import apply_hf_compatibility
from backend.app.deobfuscation.prompt_builder import PromptBuilder
from backend.app.deobfuscation.code_repair import CodeRepairEngine
from backend.app.deobfuscation.rule_baseline import RuleBasedBaselineDeobfuscator

logger = get_logger("model_manager")


class ModelManager:
    """Manages AI code deobfuscation models (e.g. CodeT5+) with persistent caching and local checkpoint support."""

    _instance: Optional["ModelManager"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ModelManager, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        apply_hf_compatibility()
        self.device = self._detect_device()
        self.model_name = settings.BASE_MODEL
        self.active_checkpoint_path: Optional[str] = None
        self.tokenizer = None
        self.model = None
        self.is_loaded = False
        self.is_fine_tuned = False
        self.load_error: Optional[str] = None
        self._initialized = True
        logger.info(f"ModelManager initialized. Target Device: {self.device}")

    def get_model_status(self) -> Dict[str, Any]:
        """Returns current status and identifier of the deobfuscation model."""
        return {
            "model_identifier": self.model_name,
            "device": self.device,
            "model_loaded": self.is_loaded,
            "is_fine_tuned": self.is_fine_tuned,
            "active_checkpoint_path": self.active_checkpoint_path,
            "load_error": self.load_error,
        }

    @classmethod
    def get_latest_checkpoint(cls) -> Optional[Path]:
        """Discovers newest fine-tuned local checkpoint in settings.MODELS_DIR."""
        models_dir = settings.MODELS_DIR
        if not models_dir.exists():
            return None
        ckpts = []
        for p in models_dir.iterdir():
            if p.is_dir() and (
                (p / "model.safetensors").exists()
                or (p / "pytorch_model.bin").exists()
                or (p / "config.json").exists()
            ):
                ckpts.append(p)
        if not ckpts:
            return None
        ckpts.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        return ckpts[0]

    def load_best_checkpoint(self, force_reload: bool = False) -> bool:
        """Loads latest local checkpoint if available, else falls back to base model."""
        latest = self.get_latest_checkpoint()
        if latest is not None:
            return self.load_model(str(latest), force_reload=force_reload)
        return self.load_model(self.model_name, force_reload=force_reload)

    def _detect_device(self) -> str:
        if torch is None:
            return "cpu"
        if settings.DEVICE in ["cuda", "cpu"]:
            if settings.DEVICE == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA requested but not available. Falling back to CPU.")
                return "cpu"
            return settings.DEVICE

        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"

    def load_model(self, model_name_or_path: Optional[str] = None, force_reload: bool = False) -> bool:
        """Loads pretrained or fine-tuned Transformer and tokenizer into memory with caching."""
        if torch is None:
            self.load_error = "Optional ML dependencies are not installed"
            return False
        target_path = model_name_or_path or self.model_name
        if self.is_loaded and not force_reload and (self.active_checkpoint_path == target_path):
            return True

        apply_hf_compatibility()
        logger.info(f"Attempting to load model: {target_path} on {self.device}...")
        try:
            from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

            self.tokenizer = AutoTokenizer.from_pretrained(
                target_path,
                trust_remote_code=True,
                local_files_only=False,
            )
            self.model = AutoModelForSeq2SeqLM.from_pretrained(
                target_path,
                trust_remote_code=True,
                torch_dtype=torch.float32 if self.device == "cpu" else torch.float16,
            )
            self.model.to(self.device)
            self.model.eval()
            self.is_loaded = True
            self.active_checkpoint_path = str(target_path)
            self.is_fine_tuned = ("train_" in str(target_path)) or ("checkpoint" in str(target_path))
            self.load_error = None
            logger.info(f"Successfully loaded {target_path} on {self.device} (Fine-tuned: {self.is_fine_tuned}).")
            return True
        except Exception as e:
            self.load_error = f"Model load failed: {str(e)}"
            self.is_loaded = False
            logger.warning(f"Could not load transformer {target_path}: {str(e)}. Rule-based fallback active.")
            return False

    def reconstruct(
        self,
        obfuscated_code: str,
        ast_summary: Optional[Dict[str, Any]] = None,
        cfg_summary: Optional[Dict[str, Any]] = None,
        obfuscation_patterns: Optional[Dict[str, Any]] = None,
        use_structural_prompt: bool = True,
        enable_repair: bool = True,
        temperature: float = 0.0,
        num_beams: int = 3,
        max_output_tokens: int = 512,
    ) -> Dict[str, Any]:
        """
        Executes code reconstruction. Uses Transformer if available,
        otherwise uses RuleBasedBaselineDeobfuscator with clear attribution.
        Strictly respects enable_repair flag to prevent baseline ablation contamination.
        """
        start_time = time.time()

        # Build conditioning prompt
        if use_structural_prompt:
            prompt = PromptBuilder.build_structure_aware_prompt(
                obfuscated_code=obfuscated_code,
                ast_summary=ast_summary,
                cfg_summary=cfg_summary,
                obfuscation_patterns=obfuscation_patterns,
            )
            mode_name = "Structure-Aware Transformer Pipeline"
        else:
            prompt = PromptBuilder.build_seq2seq_prompt(obfuscated_code)
            mode_name = "Transformer-Only Seq2Seq Baseline"

        fallback_used = False

        # If model is loaded, perform Transformer inference
        if self.is_loaded and self.model is not None and self.tokenizer is not None:
            try:
                inputs = self.tokenizer(
                    prompt,
                    return_tensors="pt",
                    max_length=settings.MAX_SOURCE_LENGTH,
                    truncation=True,
                    padding="max_length",
                ).to(self.device)

                with torch.no_grad():
                    gen_kwargs = {
                        "max_length": max_output_tokens,
                        "num_beams": num_beams,
                        "early_stopping": True,
                    }
                    if temperature > 0.0:
                        gen_kwargs["do_sample"] = True
                        gen_kwargs["temperature"] = temperature
                    else:
                        gen_kwargs["do_sample"] = False

                    outputs = self.model.generate(**inputs, **gen_kwargs)
                    raw_reconstructed = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
                    model_engine_used = (
                        f"{self.active_checkpoint_path or self.model_name} "
                        f"({'Fine-Tuned' if self.is_fine_tuned else 'Pretrained'}, {self.device})"
                    )
            except Exception as e:
                logger.error(f"Transformer inference error: {e}. Degrading to RuleBaseline.")
                baseline_res = RuleBasedBaselineDeobfuscator.deobfuscate(obfuscated_code)
                raw_reconstructed = baseline_res["reconstructed_code"]
                model_engine_used = "RuleBasedBaseline (Transformer Inference Error Fallback)"
                fallback_used = True
        else:
            # Deterministic static rule baseline
            baseline_res = RuleBasedBaselineDeobfuscator.deobfuscate(obfuscated_code)
            raw_reconstructed = baseline_res["reconstructed_code"]
            model_engine_used = "Rule-Based Reconstruction Engine (Baseline / Pre-trained weights not initialized)"
            fallback_used = True

        # Extract tier reports
        tier_reports = baseline_res.get("tier_reports", {}) if "baseline_res" in locals() else {}
        if not tier_reports:
            from backend.app.deobfuscation.structural_reconstructor import StructuralDeobfuscator
            struct_res = StructuralDeobfuscator.deobfuscate(obfuscated_code)
            tier_reports = struct_res.get("tier_reports", {})

        # Controlled AST repair: strictly gated on enable_repair flag
        if enable_repair:
            repair_result = CodeRepairEngine.validate_and_repair(raw_reconstructed)
            final_code = repair_result["repaired_code"]
            is_syntax_valid = repair_result["success"]
            repaired_by_ast = repair_result["repaired"]
            repair_cycles = repair_result["repair_cycles"]
            validation_error = repair_result["validation_error"]
        else:
            final_code = raw_reconstructed
            repaired_by_ast = False
            repair_cycles = 0
            try:
                ast.parse(final_code)
                is_syntax_valid = True
                validation_error = None
            except SyntaxError as se:
                is_syntax_valid = False
                validation_error = f"Syntax error line {se.lineno}: {se.msg}"
            except Exception as ex:
                is_syntax_valid = False
                validation_error = str(ex)

        elapsed = round(time.time() - start_time, 3)

        inference_config = {
            "model_name": self.active_checkpoint_path or (self.model_name if self.is_loaded else "RuleBasedBaseline (Fallback)"),
            "device": self.device,
            "deterministic": temperature == 0.0,
            "temperature": temperature,
            "num_beams": num_beams,
            "max_output_tokens": max_output_tokens,
            "used_structural_prompt": use_structural_prompt,
            "enable_repair": enable_repair,
            "is_fine_tuned": self.is_fine_tuned,
            "fallback_used": fallback_used,
        }

        return {
            "success": True,
            "mode": mode_name,
            "engine": model_engine_used,
            "fallback_used": fallback_used,
            "is_fine_tuned": self.is_fine_tuned,
            "prompt_used": prompt,
            "raw_candidate_code": raw_reconstructed,
            "reconstructed_code": final_code,
            "syntax_valid": is_syntax_valid,
            "repaired_by_ast_engine": repaired_by_ast,
            "repair_cycles": repair_cycles,
            "validation_error": validation_error,
            "tier_reports": tier_reports,
            "embedded_source_recovered": tier_reports.get("tier1_encoding_recovery", {}).get("embedded_source_recovered", False),
            "wrappers_removed_count": tier_reports.get("tier3_structural_reconstruction", {}).get("dynamic_wrappers_removed_count", 0),
            "inference_time_seconds": elapsed,
            "inference_config": inference_config,
        }


model_manager = ModelManager()
