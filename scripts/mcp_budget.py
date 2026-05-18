from __future__ import annotations

import os
from typing import Any


def _int_env(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _float_env(name: str, default: float) -> float:
    value = os.environ.get(name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _positive(value: int, default: int) -> int:
    return value if value > 0 else default


SEARCH_TIME_BUDGET_SEC = _positive(_int_env("IFX_MCP_SEARCH_TIME_BUDGET_SEC", 75), 75)
STALE_QUERY_LIMIT = _positive(_int_env("IFX_MCP_STALE_QUERY_LIMIT", 2), 2)
EARLY_STOP_QUALITY = max(0.0, min(1.0, _float_env("IFX_MCP_EARLY_STOP_QUALITY", 0.72)))
EARLY_STOP_RESULTS = _positive(_int_env("IFX_MCP_EARLY_STOP_RESULTS", 3), 3)
MAX_READ_MESSAGES = _positive(_int_env("IFX_MCP_MAX_READ_MESSAGES", 8), 8)
MAX_READ_CHARS = _positive(_int_env("IFX_MCP_MAX_READ_CHARS", 6000), 6000)
MAX_REPLY_SNIPPETS = _positive(_int_env("IFX_MCP_MAX_REPLY_SNIPPETS", 5), 5)


def per_query_limit(limit: int, cap: int) -> int:
    requested = _positive(int(limit), 1)
    return max(requested, min(requested * 2, cap))


def budget_snapshot(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "search_time_budget_sec": SEARCH_TIME_BUDGET_SEC,
        "stale_query_limit": STALE_QUERY_LIMIT,
        "early_stop_quality": EARLY_STOP_QUALITY,
        "early_stop_results": EARLY_STOP_RESULTS,
        "max_read_messages": MAX_READ_MESSAGES,
        "max_read_chars": MAX_READ_CHARS,
        "max_reply_snippets": MAX_REPLY_SNIPPETS,
        "env_overrides": {
            key: value
            for key, value in {
                "IFX_MCP_SEARCH_TIME_BUDGET_SEC": os.environ.get("IFX_MCP_SEARCH_TIME_BUDGET_SEC"),
                "IFX_MCP_STALE_QUERY_LIMIT": os.environ.get("IFX_MCP_STALE_QUERY_LIMIT"),
                "IFX_MCP_EARLY_STOP_QUALITY": os.environ.get("IFX_MCP_EARLY_STOP_QUALITY"),
                "IFX_MCP_EARLY_STOP_RESULTS": os.environ.get("IFX_MCP_EARLY_STOP_RESULTS"),
                "IFX_MCP_MAX_READ_MESSAGES": os.environ.get("IFX_MCP_MAX_READ_MESSAGES"),
                "IFX_MCP_MAX_READ_CHARS": os.environ.get("IFX_MCP_MAX_READ_CHARS"),
                "IFX_MCP_MAX_REPLY_SNIPPETS": os.environ.get("IFX_MCP_MAX_REPLY_SNIPPETS"),
            }.items()
            if value is not None
        },
    }
    data.update({key: value for key, value in overrides.items() if value is not None})
    return data
