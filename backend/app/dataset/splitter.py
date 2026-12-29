"""
Dataset splitting engine enforcing strict Zero Data Leakage by partitioning exclusively on Program ID.
Guarantees that no base program or variant appears in more than one partition.
Partitions:
- Train: P001 to P070 (70%)
- Validation: P071 to P085 (15%)
- Test: P086 to P100 (15%)
"""

import json
import shutil
from pathlib import Path
from typing import Dict, Any, List, Set, Tuple
from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger

logger = get_logger("dataset_splitter")


class DatasetSplitter:
    """Partitions the dataset by Program ID and copies files to train/val/test directories."""

    def __init__(self):
        self.metadata_file = settings.METADATA_FILE
        self.train_dir = settings.TRAIN_DATASET_DIR
        self.val_dir = settings.VAL_DATASET_DIR
        self.test_dir = settings.TEST_DATASET_DIR

    @staticmethod
    def get_split_assignment(program_id: str) -> str:
        """Determines partition based on numeric suffix of Program ID."""
        try:
            num = int(program_id.replace("P", ""))
            if 1 <= num <= 70:
                return "train"
            elif 71 <= num <= 85:
                return "validation"
            elif 86 <= num <= 100:
                return "test"
        except ValueError:
            pass
        return "train"

    def split_and_distribute(self) -> Dict[str, Any]:
        """Reads metadata JSONL and verifies zero data leakage."""
        if not self.metadata_file.exists():
            raise FileNotFoundError(f"Manifest file not found: {self.metadata_file}. Run generation first.")

        self.train_dir.mkdir(parents=True, exist_ok=True)
        self.val_dir.mkdir(parents=True, exist_ok=True)
        self.test_dir.mkdir(parents=True, exist_ok=True)

        split_counts = {"train": 0, "validation": 0, "test": 0}
        split_pids: Dict[str, Set[str]] = {"train": set(), "validation": set(), "test": set()}

        records: List[Dict[str, Any]] = []
        with open(self.metadata_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    pid = rec["program_id"]
                    split_name = self.get_split_assignment(pid)
                    rec["split"] = split_name
                    split_counts[split_name] += 1
                    split_pids[split_name].add(pid)
                    records.append(rec)

                    # Normalize paths to cross-platform POSIX
                    rec["original_file"] = rec["original_file"].replace("\\", "/")
                    rec["obfuscated_file"] = rec["obfuscated_file"].replace("\\", "/")

                    # Copy obfuscated file into appropriate directory
                    src_path = settings.BASE_DIR / Path(rec["obfuscated_file"])
                    target_dir = getattr(self, f"{split_name}_dir" if split_name != "validation" else "val_dir")
                    target_path = target_dir / Path(rec["obfuscated_file"]).name
                    if src_path.exists():
                        shutil.copy2(src_path, target_path)

        # CRITICAL ASSERTION: Zero Data Leakage across partitions
        train_val_overlap = split_pids["train"] & split_pids["validation"]
        train_test_overlap = split_pids["train"] & split_pids["test"]
        val_test_overlap = split_pids["validation"] & split_pids["test"]

        if train_val_overlap or train_test_overlap or val_test_overlap:
            leak_msg = (
                f"FATAL DATA LEAKAGE: Overlaps detected! "
                f"Train/Val: {train_val_overlap}, Train/Test: {train_test_overlap}, Val/Test: {val_test_overlap}"
            )
            logger.error(leak_msg)
            raise AssertionError(leak_msg)

        # Overwrite manifest with partition assignments included
        with open(self.metadata_file, "w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec) + "\n")

        logger.info(f"Dataset split complete with Zero Leakage: {split_counts}")
        return {
            "success": True,
            "zero_leakage_verified": True,
            "split_counts": split_counts,
            "train_programs": sorted(list(split_pids["train"])),
            "validation_programs": sorted(list(split_pids["validation"])),
            "test_programs": sorted(list(split_pids["test"])),
        }
