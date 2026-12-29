"""
Structured logging configuration for DISSECT.
Logs analysis milestones, pipeline steps, and security events without dumping full source.
"""

import logging
import sys
from typing import Optional


class AnalysisIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "analysis_id"):
            record.analysis_id = "SYSTEM"
        return True


def setup_logger(name: str = "dissect", level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(level)
        handler = logging.StreamHandler(sys.stdout)
        handler.addFilter(AnalysisIdFilter())
        formatter = logging.Formatter(
            fmt="[%(asctime)s] [%(levelname)s] [%(name)s] [AnalysisID: %(analysis_id)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


class AnalysisLoggerAdapter(logging.LoggerAdapter):
    """Logs messages enriched with an analysis_id."""
    def __init__(self, logger: logging.Logger, analysis_id: Optional[str] = None):
        super().__init__(logger, {"analysis_id": analysis_id or "SYSTEM"})

    def process(self, msg, kwargs):
        kwargs.setdefault("extra", {})
        kwargs["extra"].update(self.extra)
        return msg, kwargs


base_logger = setup_logger()


def get_logger(analysis_id: Optional[str] = None) -> AnalysisLoggerAdapter:
    return AnalysisLoggerAdapter(base_logger, analysis_id)
