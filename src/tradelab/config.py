"""Project-wide settings."""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

# Downloaded data (bars, calendars). Override with $TRADELAB_CACHE_DIR.
CACHE_DIR = Path(os.environ.get("TRADELAB_CACHE_DIR") or REPO_ROOT / ".cache")

# Generated charts and reports.
OUTPUT_DIR = REPO_ROOT / "outputs"
