"""
OpsLens AI — In-memory session store.
Holds DataFrames between the /analyze and /export calls.
In production, replace with Redis + S3 presigned URLs.
"""

from __future__ import annotations
import asyncio
import time
from typing import Any
import pandas as pd

_SESSIONS: dict[str, dict[str, Any]] = {}
_TTL_SECONDS = 900   # 15 minutes


def save_session(session_id: str, df: pd.DataFrame, pre: Any, filename: str) -> None:
    _SESSIONS[session_id] = {
        "df": df,
        "pre": pre,
        "filename": filename,
        "ts": time.time(),
    }


def get_session(session_id: str) -> dict[str, Any] | None:
    sess = _SESSIONS.get(session_id)
    if not sess:
        return None
    if time.time() - sess["ts"] > _TTL_SECONDS:
        del _SESSIONS[session_id]
        return None
    return sess


def purge_expired() -> int:
    now = time.time()
    expired = [k for k, v in _SESSIONS.items() if now - v["ts"] > _TTL_SECONDS]
    for k in expired:
        del _SESSIONS[k]
    return len(expired)
