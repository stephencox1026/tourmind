"""Pytest configuration."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def pytest_sessionstart(session) -> None:
    subprocess.run(
        [sys.executable, "-m", "scripts.seed_demo"],
        cwd=ROOT,
        check=True,
        env={**__import__("os").environ, "TOURMIND_OFFLINE": "true"},
    )
