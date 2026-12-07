"""Settings and paths. The backend is a thin adapter: all science lives in the `ayurveda_kg` package at the repository root.

The engine modules read their inputs through paths relative to the repository root (``data/processed/kg`` and so on), so importing
this module puts the repository root on ``sys.path`` and makes it the working directory. That is deliberate and documented in
docs/DECISION_LOG.md (D-004): it lets the engine be reused unchanged instead of copied.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
os.chdir(REPO_ROOT)

APP_NAME = "Ayurveda Research Lab"
APP_SUBTITLE = "Explainable Herb–Drug Interaction Research"
APP_VERSION = "0.1.0"

# Shown on every page of the app and in every export. Wording is fixed by the project brief.
NOTICE = ("Research hypothesis only. Predictions are based on computational and biological evidence and are not clinical "
          "interaction probabilities, medical advice or a substitute for professional assessment.")

# Local-only by design: IMPPAT is CC BY-NC-ND 4.0, so derived data must not be served beyond this computer.
HOST = "127.0.0.1"
PORT = 8000
CORS_ORIGINS = [f"http://{h}:{p}" for h in ("127.0.0.1", "localhost") for p in (5173, 4173)]

DATA = REPO_ROOT / "data"
PROCESSED = DATA / "processed"
RAW = DATA / "raw"
KG_DIR = PROCESSED / "kg"
LABELS_PATH = PROCESSED / "labels" / "silver.parquet"
PHASE4_DIR = PROCESSED / "phase4"
PHASE5_DIR = PROCESSED / "phase5"
GOLD_PATH = DATA / "gold" / "gold_hdi.csv"
MANIFEST_PATH = DATA / "manifest.json"
SCOPE_PATH = REPO_ROOT / "config" / "scope.yaml"
LOG_LEVEL = os.environ.get("EDISEM_LOG_LEVEL", "INFO")
