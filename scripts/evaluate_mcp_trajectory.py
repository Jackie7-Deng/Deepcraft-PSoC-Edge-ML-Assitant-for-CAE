from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVENTS = ROOT / "governance" / "mcp_trace_events.jsonl"
DEFAULT_RULES = ROOT / "governance" / "mcp_tool_trajectory_rules.json"


def load_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        events.append(json.loads(line))
    return events


def load_rules(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload.get("rules", [])


def group_by_trace(events: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for event in events:
        trace_id = str(event.get("trace_id") or "unknown")
        grouped.setdefault(trace_id, []).append(event)
    for items in grouped.values():
        items.sort(key=lambda item: item.get("timestamp_utc", ""))
    return grouped


def event_tool(event: dict[str, Any]) -> str:
    return str(event.get("tool_name") or "")


def has_allowed_metadata(event: dict[str, Any], keys: list[str]) -> bool:
    metadata = event.get("metadata")
    if not isinstance(metadata, dict):
        return False
    for key in keys:
        value = metadata.get(key)
        if value not in (None, "", [], {}):
            return True
    return False


def matching_events(events: list[dict[str, Any]], rule: dict[str, Any]) -> list[tuple[int, dict[str, Any]]]:
    matches: list[tuple[int, dict[str, Any]]] = []
    when_tool = rule.get("when_tool")
    when_any_tool = set(rule.get("when_any_tool") or [])
    when_event_type = rule.get("when_event_type")
    for index, event in enumerate(events):
        if event.get("event_type") != "span_start" and not when_event_type:
            continue
        metadata = event.get("metadata") if isinstance(event.get("metadata"), dict) else {}
        if when_tool and event_tool(event) == when_tool:
            matches.append((index, event))
        elif when_any_tool and event_tool(event) in when_any_tool:
            matches.append((index, event))
        elif when_event_type and (event.get("event_type") == when_event_type or metadata.get("event_type") == when_event_type):
            matches.append((index, event))
    return matches


def evaluate(events: list[dict[str, Any]], rules: list[dict[str, Any]]) -> dict[str, Any]:
    grouped = group_by_trace(events)
    violations: list[dict[str, Any]] = []
    for trace_id, trace_events in grouped.items():
        for rule in rules:
            required = set(rule.get("must_have_before_any") or [])
            allowed_metadata = list(rule.get("allow_metadata_keys") or [])
            for index, event in matching_events(trace_events, rule):
                if allowed_metadata and has_allowed_metadata(event, allowed_metadata):
                    continue
                prior_tools = {event_tool(item) for item in trace_events[:index]}
                if required and prior_tools.isdisjoint(required):
                    violations.append(
                        {
                            "trace_id": trace_id,
                            "rule_id": rule.get("id"),
                            "severity": rule.get("severity", "warning"),
                            "tool_name": event_tool(event),
                            "event_type": event.get("event_type"),
                            "message": rule.get("message"),
                        }
                    )
    return {
        "event_count": len(events),
        "trace_count": len(grouped),
        "violation_count": len(violations),
        "error_count": sum(1 for item in violations if item.get("severity") == "error"),
        "warning_count": sum(1 for item in violations if item.get("severity") == "warning"),
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate MCP trace tool-call trajectories against governance rules.")
    parser.add_argument("--events", default=str(DEFAULT_EVENTS))
    parser.add_argument("--rules", default=str(DEFAULT_RULES))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    result = evaluate(load_events(Path(args.events)), load_rules(Path(args.rules)))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"events: {result['event_count']}")
        print(f"traces: {result['trace_count']}")
        print(f"violations: {result['violation_count']} (errors={result['error_count']}, warnings={result['warning_count']})")
        for item in result["violations"][:20]:
            print(f"- [{item['severity']}] {item['trace_id']} {item['rule_id']}: {item['message']}")
    return 1 if result["error_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
