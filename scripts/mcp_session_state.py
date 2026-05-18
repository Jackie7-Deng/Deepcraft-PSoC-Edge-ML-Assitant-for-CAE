from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = ROOT / "governance" / "investigation_sessions"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_session_id(value: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "-" for ch in value.strip())
    cleaned = "-".join(part for part in cleaned.split("-") if part)
    return cleaned[:80] or "session"


def state_path(session_id: str) -> Path:
    return STATE_DIR / f"{safe_session_id(session_id)}.json"


def load_state(session_id: str) -> dict[str, Any]:
    path = state_path(session_id)
    if not path.exists():
        return {
            "session_id": safe_session_id(session_id),
            "created_at_utc": utc_now(),
            "updated_at_utc": utc_now(),
            "intake": {},
            "selected_sources": [],
            "tool_events": [],
            "evidence": [],
            "decisions": [],
            "pending_human_confirmations": [],
            "report_path": "",
            "backfill_status": "not_requested",
        }
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(state: dict[str, Any]) -> Path:
    session_id = safe_session_id(str(state.get("session_id") or "session"))
    state["session_id"] = session_id
    state["updated_at_utc"] = utc_now()
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    path = state_path(session_id)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def append_event(session_id: str, event_type: str, payload: dict[str, Any]) -> Path:
    state = load_state(session_id)
    state.setdefault("tool_events", []).append(
        {
            "timestamp_utc": utc_now(),
            "event_type": event_type,
            "payload": payload,
        }
    )
    return save_state(state)


def add_pending_confirmation(session_id: str, reason: str, payload: dict[str, Any] | None = None) -> Path:
    state = load_state(session_id)
    state.setdefault("pending_human_confirmations", []).append(
        {
            "timestamp_utc": utc_now(),
            "reason": reason,
            "payload": payload or {},
            "status": "pending",
        }
    )
    return save_state(state)
