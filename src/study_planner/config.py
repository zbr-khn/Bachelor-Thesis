"""Central project configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
DEFAULT_COURSES_FILE = DATA_DIR / "courses.json"
DEFAULT_AVAILABILITY_FILE = DATA_DIR / "availability.csv"
MAX_REVISIONS = 2
DEFAULT_AVAILABLE_HOURS = 2.0
DEFAULT_SESSION_MINUTES = 60
DEFAULT_MODEL = "gpt-5.6-sol"


@dataclass(frozen=True)
class Settings:
    """Runtime settings without secret values."""

    project_root: Path = PROJECT_ROOT
    data_dir: Path = DATA_DIR
    results_dir: Path = RESULTS_DIR
    openai_model: str = DEFAULT_MODEL


def get_settings() -> Settings:
    """Build settings from safe environment values."""
    return Settings(openai_model=os.getenv("OPENAI_MODEL", DEFAULT_MODEL))
