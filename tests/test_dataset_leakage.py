"""
Dataset integrity tests verifying ZERO DATA LEAKAGE across train/validation/test partitions.
Guarantees that all variants of any base program remain strictly within a single partition.
"""

import json
from pathlib import Path
import pytest
from backend.app.core.config import settings


def test_zero_data_leakage():
    manifest_path = settings.METADATA_FILE
    assert manifest_path.exists(), "Manifest file must exist. Run dataset generator first."

    train_pids = set()
    val_pids = set()
    test_pids = set()

    with open(manifest_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                pid = rec["program_id"]
                split = rec.get("split")
                if split == "train":
                    train_pids.add(pid)
                elif split == "validation":
                    val_pids.add(pid)
                elif split == "test":
                    test_pids.add(pid)

    assert len(train_pids) > 0, "Train partition must contain programs"
    assert len(val_pids) > 0, "Validation partition must contain programs"
    assert len(test_pids) > 0, "Test partition must contain programs"

    # Enforce Zero Leakage Assertions
    train_val_overlap = train_pids & val_pids
    train_test_overlap = train_pids & test_pids
    val_test_overlap = val_pids & test_pids

    assert not train_val_overlap, f"Data Leakage between Train and Validation: {train_val_overlap}"
    assert not train_test_overlap, f"Data Leakage between Train and Test: {train_test_overlap}"
    assert not val_test_overlap, f"Data Leakage between Validation and Test: {val_test_overlap}"

    # Verify ID range partitions
    for pid in train_pids:
        num = int(pid.replace("P", ""))
        assert 1 <= num <= 70, f"Train program {pid} out of bounds"

    for pid in val_pids:
        num = int(pid.replace("P", ""))
        assert 71 <= num <= 85, f"Validation program {pid} out of bounds"

    for pid in test_pids:
        num = int(pid.replace("P", ""))
        assert 86 <= num <= 100, f"Test program {pid} out of bounds"
