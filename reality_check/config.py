from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)


def project_path(value: str | Path, default: str) -> Path:
    raw = Path(value or default)
    result = (PROJECT_ROOT / raw).resolve() if not raw.is_absolute() else raw.resolve()
    try:
        result.relative_to(PROJECT_ROOT)
    except ValueError as exc:
        raise ValueError("Application data paths must remain inside the project directory") from exc
    return result


DATABASE_PATH = project_path(os.getenv("SQLITE_PATH", "data/reality_check.db"), "data/reality_check.db")
HINDSIGHT_URL = os.getenv("HINDSIGHT_URL", "http://127.0.0.1:8888").rstrip("/")
HINDSIGHT_BANK_ID = os.getenv("HINDSIGHT_BANK_ID", "reality-check-demo")
RECALL_BUDGET = os.getenv("RECALL_BUDGET", "mid")
if RECALL_BUDGET not in {"low", "mid", "high"}:
    raise ValueError("RECALL_BUDGET must be one of: low, mid, high")
_groq_key = os.getenv("GROQ_API_KEY", "").strip()
GROQ_API_KEY = "" if _groq_key.casefold().startswith("replace-with-") else _groq_key
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
APP_PORT = int(os.getenv("APP_PORT", "8501"))

if urlparse(HINDSIGHT_URL).hostname not in {"localhost", "127.0.0.1", "::1"}:
    raise ValueError("Reality Check is configured to use a local Hindsight API only")
if APP_HOST not in {"localhost", "127.0.0.1", "::1"}:
    raise ValueError("Reality Check's development app must bind to loopback")

