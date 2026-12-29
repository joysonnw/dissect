"""
Core configuration settings for the DISSECT framework.
Loads parameters from YAML config and environment variables.
"""

from pathlib import Path
from typing import List, Dict, Any
import yaml
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
CONFIG_PATH = BASE_DIR / "configs" / "system_config.yaml"


class Settings(BaseSettings):
    PROJECT_NAME: str = "DISSECT"
    PROJECT_VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Paths
    BASE_DIR: Path = BASE_DIR
    DATASET_DIR: Path = BASE_DIR / "dataset"
    RAW_DATASET_DIR: Path = BASE_DIR / "dataset" / "raw"
    PROCESSED_DATASET_DIR: Path = BASE_DIR / "dataset" / "processed"
    TRAIN_DATASET_DIR: Path = BASE_DIR / "dataset" / "train"
    VAL_DATASET_DIR: Path = BASE_DIR / "dataset" / "validation"
    TEST_DATASET_DIR: Path = BASE_DIR / "dataset" / "test"
    METADATA_FILE: Path = BASE_DIR / "dataset" / "metadata" / "dataset_manifest.jsonl"
    MODELS_DIR: Path = BASE_DIR / "ml" / "models"
    REPORTS_DIR: Path = BASE_DIR / "reports"
    
    # Security & Input Constraints
    MAX_SOURCE_BYTES: int = 512000
    ALLOW_EXECUTION: bool = False  # NEVER True: DISSECT performs static analysis only
    ALLOWED_EXTENSIONS: List[str] = [".py", ".txt"]
    
    # Hardware & Model
    DEVICE: str = "auto"
    BASE_MODEL: str = "Salesforce/codet5p-220m"
    FALLBACK_TO_RULE_ENGINE: bool = True
    MAX_SOURCE_LENGTH: int = 512
    MAX_TARGET_LENGTH: int = 512
    NUM_BEAMS: int = 3
    MAX_REPAIR_ITERATIONS: int = 3
    
    # SQLite local metadata database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'dissect.db'}"

    @classmethod
    def load_from_yaml(cls) -> "Settings":
        settings = cls()
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f)
                if "security" in cfg:
                    settings.MAX_SOURCE_BYTES = cfg["security"].get("max_source_bytes", settings.MAX_SOURCE_BYTES)
                if "model" in cfg:
                    settings.BASE_MODEL = cfg["model"].get("base_model", settings.BASE_MODEL)
                    settings.FALLBACK_TO_RULE_ENGINE = cfg["model"].get("fallback_to_rule_engine", True)
        return settings


settings = Settings.load_from_yaml()
