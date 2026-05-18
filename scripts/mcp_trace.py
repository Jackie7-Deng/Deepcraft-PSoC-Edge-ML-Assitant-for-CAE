from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
TRACE_EVENTS_PATH = ROOT / "governance" / "mcp_trace_events.jsonl"


def _enabled() -> bool:
    return os.environ.get("IFX_MCP_TRACE_ENABLED", "1").lower() not in {"0", "false", "no", "off"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_trace_id(prefix: str = "mcp") -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{prefix}-{stamp}-{uuid.uuid4().hex[:10]}"


def new_span_id() -> str:
    return uuid.uuid4().hex[:12]


def _compact(value: Any, limit: int = 500) -> Any:
    if isinstance(value, str):
        text = " ".join(value.split())
        return text if len(text) <= limit else text[: limit - 3] + "..."
    if isinstance(value, dict):
        return {str(k): _compact(v, limit=limit) for k, v in value.items()}
    if isinstance(value, list):
        return [_compact(item, limit=limit) for item in value[:20]]
    return value


def summarize_payload(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {"type": type(payload).__name__}
    diagnostics = payload.get("diagnostics", {}) if isinstance(payload.get("diagnostics"), dict) else {}
    summary: dict[str, Any] = {
        "status": payload.get("status"),
        "query": payload.get("query"),
        "queries_tried": payload.get("queries_tried"),
        "result_count": diagnostics.get("result_count", len(payload.get("results", []) or [])),
        "stop_reason": diagnostics.get("stop_reason"),
        "result_quality_score": diagnostics.get("result_quality_score"),
        "page_url": payload.get("page_url"),
        "detail_url": payload.get("detail_url"),
        "case_number": payload.get("case_number"),
        "blocked_code": payload.get("blocked_code"),
    }
    return {key: _compact(value) for key, value in summary.items() if value not in (None, "", [])}


def log_event(
    *,
    event_type: str,
    tool_name: str,
    trace_id: str,
    span_id: str,
    parent_span_id: str | None = None,
    status: str | None = None,
    elapsed_ms: int | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    if not _enabled():
        return
    event = {
        "timestamp_utc": _utc_now(),
        "event_type": event_type,
        "tool_name": tool_name,
        "trace_id": trace_id,
        "span_id": span_id,
        "parent_span_id": parent_span_id,
        "status": status,
        "elapsed_ms": elapsed_ms,
        "metadata": _compact(metadata or {}),
    }
    TRACE_EVENTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with TRACE_EVENTS_PATH.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(event, ensure_ascii=False) + "\n")


def start_span(tool_name: str, *, trace_id: str | None = None, parent_span_id: str | None = None, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    span = {
        "trace_id": trace_id or new_trace_id(),
        "span_id": new_span_id(),
        "parent_span_id": parent_span_id,
        "tool_name": tool_name,
        "started": time.perf_counter(),
    }
    log_event(
        event_type="span_start",
        tool_name=tool_name,
        trace_id=span["trace_id"],
        span_id=span["span_id"],
        parent_span_id=parent_span_id,
        status="started",
        metadata=metadata,
    )
    return span


def end_span(span: dict[str, Any], *, payload: Any = None, error: str | None = None) -> dict[str, Any]:
    elapsed_ms = int((time.perf_counter() - float(span.get("started", time.perf_counter()))) * 1000)
    status = "error" if error else "ok"
    metadata = {"error": error} if error else summarize_payload(payload)
    log_event(
        event_type="span_end",
        tool_name=str(span["tool_name"]),
        trace_id=str(span["trace_id"]),
        span_id=str(span["span_id"]),
        parent_span_id=span.get("parent_span_id"),
        status=status,
        elapsed_ms=elapsed_ms,
        metadata=metadata,
    )
    return {
        "trace_id": span["trace_id"],
        "span_id": span["span_id"],
        "parent_span_id": span.get("parent_span_id"),
        "elapsed_ms": elapsed_ms,
        "status": status,
    }


def attach_trace(payload: dict[str, Any], trace_meta: dict[str, Any]) -> dict[str, Any]:
    diagnostics = payload.get("diagnostics")
    if not isinstance(diagnostics, dict):
        diagnostics = {}
    diagnostics["trace"] = {
        "trace_id": trace_meta.get("trace_id"),
        "span_id": trace_meta.get("span_id"),
        "parent_span_id": trace_meta.get("parent_span_id"),
        "tool_elapsed_ms": trace_meta.get("elapsed_ms"),
        "trace_events_path": str(TRACE_EVENTS_PATH.relative_to(ROOT)),
    }
    payload["diagnostics"] = diagnostics
    return payload
