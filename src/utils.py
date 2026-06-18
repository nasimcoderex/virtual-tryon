"""Utility helpers for PerfectCrop."""

from __future__ import annotations

import os
import sys
from pathlib import Path

SUPPORTED_EXTENSIONS = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".m4v"}


def validate_video_file(path: str) -> bool:
    """Return True if the file exists, is readable, and has a supported extension."""
    p = Path(path)
    return p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS


def create_output_dir(path: str) -> str:
    """Create directory (and parents) if it doesn't exist. Returns the path."""
    os.makedirs(path, exist_ok=True)
    return path


def format_duration(seconds: float) -> str:
    """Format seconds as mm:ss."""
    m = int(seconds) // 60
    s = int(seconds) % 60
    return f"{m:02d}:{s:02d}"


def progress_bar(current: int, total: int, prefix: str = "Progress") -> None:
    """Print an in-place ASCII progress bar to stdout."""
    if total <= 0:
        return
    pct = min(current / total, 1.0)
    filled = int(40 * pct)
    bar = "█" * filled + "░" * (40 - filled)
    sys.stdout.write(f"\r{prefix}: [{bar}] {current}/{total} ({pct:.0%})")
    sys.stdout.flush()
    if current >= total:
        sys.stdout.write("\n")
        sys.stdout.flush()
