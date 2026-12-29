"""
Main FastAPI Application Entrypoint for DISSECT:
AI-Driven Static Malware Deobfuscation and Semantic Reconstruction System.
"""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from backend.app.core.config import settings
from backend.app.core.logging_config import setup_logger
from backend.app.core.scan_scope import scan_scope
from backend.app.monitoring.fs_monitor import fs_monitor
from backend.app.db.database import db
from backend.app.api.v1.endpoints import router as api_router

logger = setup_logger("dissect_main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure required directories exist
    logger.info("Initializing DISSECT System...")
    for d in [
        settings.DATASET_DIR,
        settings.RAW_DATASET_DIR,
        settings.PROCESSED_DATASET_DIR,
        settings.TRAIN_DATASET_DIR,
        settings.VAL_DATASET_DIR,
        settings.TEST_DATASET_DIR,
        settings.MODELS_DIR,
        settings.REPORTS_DIR,
    ]:
        d.mkdir(parents=True, exist_ok=True)

    # Restore persisted scan roots & exclusions from SQLite
    saved_roots = db.get_all_scan_roots()
    for root in saved_roots:
        scan_scope.add_approved_root(root)
    saved_exclusions = db.get_all_exclusions()
    for ex in saved_exclusions:
        scan_scope.add_custom_exclusion(ex)
    logger.info(f"Loaded {len(saved_roots)} persisted scan root(s) and {len(saved_exclusions)} custom exclusion(s).")

    logger.info(f"Target Device Config: {settings.DEVICE}")
    logger.info("System operational. Zero execution guarantee: uploaded and discovered code is never executed.")
    yield
    # Shutdown: stop filesystem monitor
    fs_monitor.stop_monitoring()
    logger.info("DISSECT System shutting down.")


app = FastAPI(
    title="DISSECT API",
    description="AI-Driven Static Malware Deobfuscation and Semantic Reconstruction System",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS configuration for local React / Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:8001",
        "http://127.0.0.1:8001",
    ],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routes
app.include_router(api_router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "system": "DISSECT",
        "description": "AI-Driven Static Malware Deobfuscation and Semantic Reconstruction System",
        "version": "1.0.0",
        "status": "online",
        "execution_allowed": False,
        "security_mode": "STRICT_STATIC_ONLY",
        "docs_url": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "security_guarantee": "No arbitrary code execution capabilities exposed",
    }
