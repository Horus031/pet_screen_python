from __future__ import annotations

import sys
from pathlib import Path


def bundled_path(filename: str) -> Path:
    """Resolve a resource both from source and from a PyInstaller bundle."""
    if hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")) / filename
    return Path(__file__).resolve().parent.parent / filename
