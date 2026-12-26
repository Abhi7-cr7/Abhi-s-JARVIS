"""Settings, read from .env. Keys never leave the server."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def get(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


REQUIRED = ("GROQ_API_KEY", "FISH_API_KEY", "FISH_VOICE_ID")


def missing() -> list[str]:
    return [name for name in REQUIRED if not get(name)]
