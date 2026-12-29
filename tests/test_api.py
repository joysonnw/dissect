"""
API and integration tests using FastAPI TestClient.
Tests endpoints, security boundaries, and strict non-execution guarantees.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["system"] == "DISSECT"
    assert data["execution_allowed"] is False
    assert data["security_mode"] == "STRICT_STATIC_ONLY"


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_analyze_endpoint():
    payload = {
        "source_code": "def hello():\n    return 'world'\nprint(hello())\n",
        "filename": "hello.py",
        "use_structural_prompt": True,
    }
    response = client.post("/api/v1/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "analysis_id" in data
    assert data["status"] == "completed"
    res = data["result"]
    assert res["lexical_info"]["success"] is True
    assert res["ast_info"]["success"] is True
    assert res["confidence_info"]["overall_reconstruction_confidence"] > 0.0


def test_analyze_empty_code_rejection():
    payload = {"source_code": "   \n\t  "}
    response = client.post("/api/v1/analyze", json=payload)
    assert response.status_code == 400


def test_dataset_statistics_endpoint():
    response = client.get("/api/v1/dataset/statistics")
    assert response.status_code == 200
    data = response.json()
    assert data["initialized"] is True
    assert data["total_base_programs"] == 100
    assert data["zero_leakage_verified"] is True


def test_history_and_analysis_status_endpoints():
    # Run an analysis
    payload = {
        "source_code": "def calc(x):\n    return x * 2\n",
        "filename": "calc.py",
        "use_structural_prompt": True,
    }
    analyze_resp = client.post("/api/v1/analyze", json=payload)
    assert analyze_resp.status_code == 200
    aid = analyze_resp.json()["analysis_id"]

    # Check history endpoint
    hist_resp = client.get("/api/v1/history")
    assert hist_resp.status_code == 200
    hist = hist_resp.json()
    assert isinstance(hist, list)
    assert len(hist) > 0
    assert any(h["analysis_id"] == aid for h in hist)

    # Check analysis status endpoint
    status_resp = client.get(f"/api/v1/analysis/{aid}/status")
    assert status_resp.status_code == 200
    s_data = status_resp.json()
    assert s_data["status"] == "completed"
    assert s_data["analysis_id"] == aid

