"""
End-to-end Pipeline Service executing the full dynamic, evidence-driven analysis and reconstruction workflow.
Updates task_queue in real-time for frontend progress tracking.
Maintains separate isolated program representations (original, working, artifacts, reconstructed).
"""

import time
import uuid
from pathlib import Path
from typing import Dict, Any, Optional

from backend.app.core.config import settings
from backend.app.core.security import validate_source_code, compute_sha256, sanitize_filename
from backend.app.core.task_queue import task_queue, StepStatus
from backend.app.core.logging_config import get_logger
from backend.app.analysis.program_parser import ProgramParser
from backend.app.analysis.lexical_analyzer import LexicalAnalyzer
from backend.app.analysis.ast_analyzer import ASTAnalyzer
from backend.app.analysis.cfg_generator import CFGGenerator
from backend.app.analysis.obfuscation_detector import ObfuscationDetector
from backend.app.analysis.feature_extractor import FeatureExtractor
from backend.app.analysis.classifier import classifier
from backend.app.deobfuscation.strategy_selector import DeobfuscationStrategySelector
from backend.app.deobfuscation.model_manager import model_manager
from backend.app.semantic.behavior_analyzer import BehaviorAnalyzer
from backend.app.semantic.ioc_extractor import IOCExtractor
from backend.app.semantic.attck_mapper import ATTCKMapper
from backend.app.semantic.semantic_explainer import SemanticExplainer
from backend.app.semantic.semantic_interpreter import SemanticInterpreter
from backend.app.confidence.confidence_engine import ConfidenceEngine
from backend.app.reports.report_generator import ReportGenerator
from backend.app.llm.provider import LLMExplanationService
from backend.app.db.database import db

logger = get_logger("pipeline_service")


class PipelineService:
    """Executes the full 11-stage static deobfuscation and semantic reconstruction pipeline."""

    @classmethod
    def execute_analysis(
        cls,
        source_code: str,
        filename: Optional[str] = None,
        reference_code: Optional[str] = None,
        use_structural_prompt: bool = True,
        temperature: float = 0.0,
        num_beams: int = 3,
        task_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Synchronously or asynchronously runs all 11 stages with progress updates."""
        aid = f"analysis_{uuid.uuid4().hex[:10]}"
        tid = task_id or f"task_{uuid.uuid4().hex[:10]}"
        
        # Ensure task record exists
        if not task_queue.get_task(tid):
            task_queue.create_analysis_task(tid)

        clean_filename = sanitize_filename(filename) if filename else "unnamed_sample.py"
        src_hash = compute_sha256(source_code)
        src_bytes = len(source_code.encode("utf-8"))

        # Isolated Program Objects
        original_program = {
            "source_code": source_code,
            "filename": clean_filename,
            "hash": src_hash,
            "size_bytes": src_bytes,
        }

        try:
            logger.info(f"[{tid}] Starting analysis for '{clean_filename}' ({src_bytes} bytes, SHA-256: {src_hash[:10]}...)")

            # Step 1: Input Validation & Bounds Check
            task_queue.update_step(tid, 1, StepStatus.RUNNING, "Validating source encoding, bounds, and security constraints...")
            is_valid, val_msg = validate_source_code(source_code, clean_filename)
            if not is_valid:
                task_queue.update_step(tid, 1, StepStatus.FAILED, val_msg)
                task_queue.mark_failed(tid, val_msg)
                raise ValueError(val_msg)
            task_queue.update_step(tid, 1, StepStatus.COMPLETED, f"Source validated successfully ({src_bytes} bytes, SHA-256: {src_hash[:8]}...)")

            # Step 2: Deterministic Program Parsing
            task_queue.update_step(tid, 2, StepStatus.RUNNING, "Parsing program tokens, AST elements, strings, and operational hooks...")
            parsed_program = ProgramParser.parse(source_code)
            lexical_info = LexicalAnalyzer.analyze(source_code)
            task_queue.update_step(tid, 2, StepStatus.COMPLETED, f"Extracted {parsed_program.get('tokens_count', 0)} tokens, {len(parsed_program.get('functions', []))} functions, {len(parsed_program.get('calls', []))} calls.")

            # Step 3: AST & Control-Flow Topology Extraction
            task_queue.update_step(tid, 3, StepStatus.RUNNING, "Analyzing Abstract Syntax Tree depth and constructing basic block CFG...")
            ast_info = ASTAnalyzer.analyze(source_code)
            cfg_gen = CFGGenerator()
            cfg_info = cfg_gen.build_cfg(source_code)
            task_queue.update_step(tid, 3, StepStatus.COMPLETED, f"AST parsed ({ast_info.get('total_nodes', 0)} nodes), CFG generated ({cfg_info.get('metrics', {}).get('node_count', 0)} blocks).")

            # Step 4: Obfuscation Detection
            task_queue.update_step(tid, 4, StepStatus.RUNNING, "Auditing code against static obfuscation pattern detectors...")
            obfuscation_info = ObfuscationDetector.detect(source_code, ast_info, lexical_info)
            p_count = obfuscation_info.get("detected_patterns_count", 0)
            score_pct = int(obfuscation_info.get("overall_obfuscation_score", 0.0) * 100)
            task_queue.update_step(tid, 4, StepStatus.COMPLETED, f"Identified {p_count} obfuscation pattern(s) (Score: {score_pct}%).")

            # Step 5: Feature Extraction & Evidence Aggregation
            task_queue.update_step(tid, 5, StepStatus.RUNNING, "Extracting static feature vectors and mapping evidence observations...")
            feature_data = FeatureExtractor.extract_features(parsed_program, obfuscation_info)
            features = feature_data["feature_vector"]
            feature_evidence = feature_data["evidence"]
            task_queue.update_step(tid, 5, StepStatus.COMPLETED, f"Extracted {len(features)} numerical features and {len(feature_evidence)} evidence observations.")

            # Step 6: Dynamic ML Threat Classification
            task_queue.update_step(tid, 6, StepStatus.RUNNING, "Executing probabilistic classification across static and behavioral features...")
            classification_res = classifier.classify_with_evidence(parsed_program, features, feature_evidence)
            pred_class = classification_res["classification"]
            pred_conf = int(classification_res["confidence"] * 100)
            task_queue.update_step(tid, 6, StepStatus.COMPLETED, f"Classification: {pred_class} (Confidence: {pred_conf}%).")

            # Step 7: Dynamic Deobfuscation Strategy Selection
            task_queue.update_step(tid, 7, StepStatus.RUNNING, "Determining optimal deobfuscation strategy based on detected patterns...")
            strategy_info = DeobfuscationStrategySelector.select_strategy(
                obfuscation_info=obfuscation_info,
                parsed_program=parsed_program,
                ast_info=ast_info,
                neural_model_available=model_manager.is_loaded,
            )
            working_program = {
                "source_code": source_code,
                "strategy": strategy_info["primary_strategy"],
                "active_passes": strategy_info["active_passes"],
            }
            task_queue.update_step(tid, 7, StepStatus.COMPLETED, f"Strategy selected: {strategy_info['strategy_label']} ({len(strategy_info['active_passes'])} active pass(es)).")

            # Step 8: Multi-Stage Deobfuscation & Reconstruction
            task_queue.update_step(tid, 8, StepStatus.RUNNING, f"Executing {strategy_info['strategy_label']} passes...")
            if strategy_info["skip_deobfuscation"]:
                rec_res = {
                    "success": True,
                    "mode": "Direct Pass (Unobfuscated Source)",
                    "engine": "Static Analyzer Direct Pass",
                    "raw_candidate_code": source_code,
                    "reconstructed_code": source_code,
                    "syntax_valid": True,
                    "repaired_by_ast_engine": False,
                    "repair_cycles": 0,
                    "validation_error": None,
                    "tier_reports": {
                        "tier1_encoding_recovery": {"payloads_extracted_count": 0, "embedded_source_recovered": False},
                        "tier2_syntactic_deobfuscation": {"constants_folded_count": 0, "dead_branches_removed_count": 0},
                        "tier3_structural_reconstruction": {"dynamic_wrappers_removed_count": 0, "secondary_asts_merged_count": 0},
                        "tier4_semantic_reconstruction": {"recovered_functions": [f["name"] for f in parsed_program.get("functions", [])], "normalized_identifiers_count": 0},
                    },
                    "embedded_source_recovered": False,
                    "wrappers_removed_count": 0,
                    "inference_time_seconds": 0.01,
                }
            else:
                rec_res = model_manager.reconstruct(
                    obfuscated_code=source_code,
                    ast_summary=ast_info,
                    cfg_summary=cfg_info,
                    obfuscation_patterns=obfuscation_info,
                    use_structural_prompt=use_structural_prompt,
                    temperature=temperature,
                    num_beams=num_beams,
                )

            repaired_code = rec_res["reconstructed_code"]
            is_candidate_valid = rec_res["syntax_valid"]
            rec_ast = ASTAnalyzer.analyze(repaired_code)
            rec_cfg = cfg_gen.build_cfg(repaired_code)
            task_queue.update_step(tid, 8, StepStatus.COMPLETED, f"Reconstruction completed using {rec_res.get('engine', 'Engine')[:35]} (Syntax: {'VALID' if is_candidate_valid else 'INVALID'}).")

            # Step 9: Behavioral Analysis & MITRE ATT&CK Mapping
            task_queue.update_step(tid, 9, StepStatus.RUNNING, "Extracting operational behaviors, IOC indicators, and mapping MITRE ATT&CK...")
            behavior_info = BehaviorAnalyzer.analyze(repaired_code)
            ioc_info = IOCExtractor.extract(repaired_code)

            # Post-reconstruction classification re-evaluation
            rec_parsed_program = ProgramParser.parse(repaired_code)
            rec_feature_data = FeatureExtractor.extract_features(rec_parsed_program, obfuscation_info)
            rec_classification_res = classifier.classify_with_evidence(
                rec_parsed_program, rec_feature_data["feature_vector"], rec_feature_data["evidence"]
            )

            # Determine effective classification (if deobfuscated payload reveals higher risk)
            risk_order = {"MALICIOUS": 3, "SUSPICIOUS": 2, "BENIGN": 1, "UNKNOWN": 0}
            pre_risk = risk_order.get(classification_res.get("classification", "UNKNOWN"), 0)
            post_risk = risk_order.get(rec_classification_res.get("classification", "UNKNOWN"), 0)
            if post_risk >= pre_risk and post_risk > 0:
                effective_classification = rec_classification_res
            else:
                effective_classification = classification_res

            mitre_mappings = ATTCKMapper.map_behaviors(
                parsed_program=rec_parsed_program if rec_parsed_program.get("syntax_valid") else parsed_program,
                obfuscation_info=obfuscation_info,
                behavior_info=behavior_info,
                ioc_info=ioc_info,
            )
            task_queue.update_step(tid, 9, StepStatus.COMPLETED, f"Identified {len(behavior_info.get('neutral_behavior_categories', []))} behavior category(s), {len(mitre_mappings)} ATT&CK technique(s).")

            # Step 10: Multi-Factor Reconstruction Confidence Estimation
            task_queue.update_step(tid, 10, StepStatus.RUNNING, "Calculating multi-factor reconstruction confidence breakdown...")
            ref_ast = ASTAnalyzer.analyze(reference_code) if reference_code else None
            ref_cfg = cfg_gen.build_cfg(reference_code) if reference_code else None
            confidence_info = ConfidenceEngine.calculate(
                obfuscated_code=source_code,
                reconstructed_code=repaired_code,
                reconstructed_ast=rec_ast,
                reconstructed_cfg=rec_cfg,
                reference_code=reference_code,
                reference_ast=ref_ast,
                reference_cfg=ref_cfg,
                tier_reports=rec_res.get("tier_reports"),
            )
            conf_pct = confidence_info.get("confidence_percentage", 0)
            task_queue.update_step(tid, 10, StepStatus.COMPLETED, f"Reconstruction Confidence: {conf_pct}% ({confidence_info.get('evaluation_mode')[:22]}).")

            # Step 11: Dynamic Semantic Explanation & Report Compilation
            task_queue.update_step(tid, 11, StepStatus.RUNNING, "Compiling intelligence report, progressive story, and research exports...")
            explanation_info = SemanticExplainer.explain(
                lexical_info=lexical_info,
                ast_info=ast_info,
                obfuscation_info=obfuscation_info,
                reconstruction_info=rec_res,
                confidence_info=confidence_info,
                behavior_info=behavior_info,
            )
            story_info = SemanticInterpreter.interpret(
                input_code=source_code,
                reconstructed_code=repaired_code,
                lexical_info=lexical_info,
                ast_info=ast_info,
                obfuscation_info=obfuscation_info,
                reconstruction_info=rec_res,
                confidence_info=confidence_info,
                behavior_info=behavior_info,
                ioc_info=ioc_info,
            )

            # Generate evidence-grounded AI forensic explanation (privacy-governed)
            llm_explanation = LLMExplanationService.generate_explanation(
                analysis_id=aid,
                filename=clean_filename,
                source_code=source_code,
                reconstructed_code=repaired_code,
                obfuscation_info=obfuscation_info,
                reconstruction_info=rec_res,
                confidence_info=confidence_info,
                behavior_info=behavior_info,
                ioc_info=ioc_info,
            )

            # Reconstructed Program Object
            reconstructed_program = {
                "source_code": repaired_code,
                "syntax_valid": is_candidate_valid,
                "confidence_score": conf_pct / 100.0,
                "engine_used": rec_res.get("engine"),
                "strategy": strategy_info["primary_strategy"],
            }

            # Assemble full analysis payload
            full_result = {
                "analysis_id": aid,
                "created_at": time.time(),
                "filename": clean_filename,
                "evaluation_mode": confidence_info.get("evaluation_mode"),
                "source_hash": src_hash,
                "input_code": source_code,
                "reference_code": reference_code,
                "original_program": original_program,
                "working_program": working_program,
                "reconstructed_program": reconstructed_program,
                "parsed_program": parsed_program,
                "features": features,
                "classification": effective_classification,
                "pre_classification": classification_res,
                "post_reconstruction_classification": rec_classification_res,
                "deobfuscation_strategy": strategy_info,
                "mitre_attck": mitre_mappings,
                "lexical_info": lexical_info,
                "ast_info": ast_info,
                "cfg_info": cfg_info,
                "obfuscation_info": obfuscation_info,
                "reconstruction_info": rec_res,
                "reconstructed_ast": rec_ast,
                "reconstructed_cfg": rec_cfg,
                "tier_reports": rec_res.get("tier_reports"),
                "deobfuscation_tiers": confidence_info.get("deobfuscation_tiers"),
                "behavior_info": behavior_info,
                "ioc_info": ioc_info,
                "confidence_info": confidence_info,
                "explanation_info": explanation_info,
                "story_info": story_info,
                "threat_assessment": story_info.get("threat_assessment", {}),
                "llm_explanation": llm_explanation,
            }

            # Persist to SQLite
            db.save_investigation(full_result, tid)

            # Generate and cache HTML, JSON, PDF reports
            rep_dir = settings.REPORTS_DIR / aid
            ReportGenerator.generate_json_report(full_result, rep_dir / "report.json")
            ReportGenerator.generate_html_report(full_result, rep_dir / "report.html")
            ReportGenerator.generate_pdf_report(full_result, rep_dir / "report.pdf")

            task_queue.update_step(tid, 11, StepStatus.COMPLETED, f"Intelligence reports published to {rep_dir.relative_to(settings.BASE_DIR)}.")
            task_queue.mark_completed(tid, full_result)

            logger.info(f"[{tid}] Analysis completed successfully in 11 steps for {aid}")
            return full_result

        except Exception as e:
            logger.error(f"Pipeline error on task {tid}: {str(e)}", exc_info=True)
            task_queue.mark_failed(tid, str(e))
            raise e
