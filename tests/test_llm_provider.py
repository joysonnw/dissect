"""
Unit & Integration Tests for LLM Provider Abstraction, Secret Screening, and Schema Validation.
"""

import pytest
from backend.app.core.scan_scope import scan_scope
from backend.app.llm.provider import SecretScreener, LLMExplanationService


def test_secret_screener_various_credentials():
    samples = [
        ("api_key = 'AIzaSyA1234567890abcdefghijklmnopqrst'", "[REDACTED_GEMINI_KEY]"),
        ("aws_key = 'AKIAIOSFODNN7EXAMPLE'", "[REDACTED_AWS_KEY]"),
        ("Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.dummy", "Bearer [REDACTED_TOKEN]"),
        ("password = 'MySecretPassword123!'", "[REDACTED_SECRET]"),
    ]
    for raw, expected_token in samples:
        redacted, detected = SecretScreener.screen_and_redact(raw)
        assert expected_token in redacted or "[REDACTED" in redacted
        assert len(detected) >= 1


def test_schema_validator_enforces_required_keys():
    incomplete_data = {
        "status": "completed",
        "summary": "This is a test summary.",
        # Missing identified_techniques, observed_behaviors, etc.
    }
    validated = LLMExplanationService._validate_schema(incomplete_data)
    assert "summary" in validated
    assert "identified_techniques" in validated
    assert isinstance(validated["identified_techniques"], list)
    assert "observed_behaviors" in validated
    assert isinstance(validated["observed_behaviors"], list)
    assert "supporting_evidence" in validated
    assert isinstance(validated["supporting_evidence"], list)
    assert "unresolved_questions" in validated
    assert isinstance(validated["unresolved_questions"], list)
    assert "limitations" in validated
    assert isinstance(validated["limitations"], list)


def test_llm_consent_enforcement():
    scan_scope.llm_external_enabled = False
    scan_scope.llm_provider = "none"

    result = LLMExplanationService.generate_explanation(
        analysis_id="aid_consent_test",
        filename="sample.py",
        source_code="import os\nos.system('dir')",
        reconstructed_code="import os\nos.system('dir')",
        obfuscation_info={"detected_patterns": [{"name": "System Execution"}]},
        reconstruction_info={"engine": "Static Engine"},
        confidence_info={"confidence_percentage": 95},
        behavior_info={"neutral_behavior_categories": ["Process / Execution"]},
        ioc_info={},
    )
    assert result["status"] == "disabled"
    assert "Privacy-First" in result["message"]
    assert "Deterministic static analysis" in result["summary"]
    # Evidence must still be populated from deterministic analysis!
    assert "System Execution" in result["identified_techniques"]
    assert "Process / Execution" in result["observed_behaviors"]
