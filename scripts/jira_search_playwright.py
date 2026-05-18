from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.mcp_budget import budget_snapshot  # noqa: E402
from scripts.search_utils import normalize_external_search_query, score_text_match  # noqa: E402


DEFAULT_CDP_URL = "http://127.0.0.1:9222"
DEFAULT_BASE_URL = "https://jirard.intra.infineon.com"
DEFAULT_PROJECT = "CDT_005497"


def normalize(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def pick_context(browser):
    if browser.contexts:
        return browser.contexts[0]
    raise RuntimeError("No browser context found. Start Edge with CDP port 9222 first.")


def looks_like_login_or_denied(body: str, url: str) -> str:
    body_low = (body or "").lower()
    url_low = (url or "").lower()
    if "skip to main content" in body_low and (" add comment" in body_low or "details type:" in body_low or "issues" in body_low):
        return ""
    if "login" in url_low or "single sign-on failed" in body_low:
        return "not_logged_in"
    login_markers = ("log in", "sign in", "username", "password", "single sign-on")
    if "log in" in body_low and any(marker in body_low for marker in login_markers):
        return "not_logged_in"
    permission_markers = (
        "does not have permission",
        "you don't have permission",
        "you do not have permission",
        "permission violation",
        "issue does not exist or you do not have permission",
    )
    if any(marker in body_low for marker in permission_markers):
        return "permission_required"
    return ""


def build_jql(query: str | None, project: str | None, jql: str | None) -> str:
    if jql:
        return normalize(jql)
    project_key = normalize(project) or DEFAULT_PROJECT
    query_text = normalize_external_search_query(query or "")
    if not query_text:
        return f'project = "{project_key}" ORDER BY updated DESC'
    safe_query = query_text.replace('"', '\\"')
    return f'project = "{project_key}" AND text ~ "{safe_query}" ORDER BY updated DESC'


def build_search_url(base_url: str, jql: str) -> str:
    return f"{base_url.rstrip('/')}/issues/?jql={quote(jql, safe='')}"


def extract_issue_list(page, limit: int, base_url: str, query: str) -> list[dict[str, Any]]:
    items = page.evaluate(
        """
        (limit) => {
          const norm = (value) => (value || '').replace(/\\s+/g, ' ').trim();
          const rows = Array.from(document.querySelectorAll('ol.issue-list li[data-key], .issue-list li[data-key]'));
          const out = [];
          const seen = new Set();
          for (const row of rows) {
            const key = row.getAttribute('data-key') || '';
            if (!key || seen.has(key)) continue;
            seen.add(key);
            const text = norm(row.innerText || row.textContent || '');
            const summary = norm(text.replace(key, ''));
            out.push({ issue_key: key, summary, row_text: text });
            if (out.length >= limit) break;
          }
          return out;
        }
        """,
        limit,
    )
    results: list[dict[str, Any]] = []
    for rank, item in enumerate(items, start=1):
        enriched = dict(item)
        enriched["jira_rank"] = rank
        enriched["url"] = f"{base_url.rstrip('/')}/browse/{item['issue_key']}"
        score, reasons = score_text_match(item.get("summary", ""), item.get("row_text", ""), query)
        enriched["score"] = score
        enriched["match_reasons"] = reasons
        results.append(enriched)
    return sorted(results, key=lambda item: (-int(item.get("score", 0)), int(item.get("jira_rank", 9999))))


def extract_result_count(body: str) -> int | None:
    match = re.search(r"\b1\s+of\s+(\d+)\b", body or "", re.IGNORECASE)
    if match:
        return int(match.group(1))
    match = re.search(r"\b(\d+)\s+suggestions?\s+available\b", body or "", re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def run_search(
    cdp_url: str,
    base_url: str,
    query: str | None,
    jql: str | None = None,
    project: str | None = DEFAULT_PROJECT,
    limit: int = 10,
) -> dict[str, Any]:
    started = time.perf_counter()
    effective_jql = build_jql(query, project, jql)
    search_url = build_search_url(base_url, effective_jql)
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(cdp_url)
        context = pick_context(browser)
        page = context.new_page()
        try:
            page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(8000)
            body = page.locator("body").inner_text(timeout=15000)
            blocked_reason = looks_like_login_or_denied(body, page.url)
            if blocked_reason:
                return {
                    "status": "blocked",
                    "source": "jira",
                    "blocked_code": f"MCP_BLOCKED:jira:{blocked_reason}",
                    "query": query,
                    "jql": effective_jql,
                    "search_url": search_url,
                    "page_url": page.url,
                    "results": [],
                    "diagnostics": {
                        "elapsed_ms": int((time.perf_counter() - started) * 1000),
                        "stop_reason": "mcp_blocked",
                        "budget": budget_snapshot(source="jira_rd", limit=limit),
                    },
                }
            results = extract_issue_list(page, limit, base_url, query or effective_jql)
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "status": "ok",
                "source": "jira",
                "query": query,
                "jql": effective_jql,
                "search_url": search_url,
                "page_url": page.url,
                "page_title": page.title(),
                "result_total_hint": extract_result_count(body),
                "results": results,
                "diagnostics": {
                    "elapsed_ms": elapsed_ms,
                    "result_count": len(results),
                    "stop_reason": "results_found" if results else "empty_results",
                    "sort": "score_desc_then_jira_rank",
                    "budget": budget_snapshot(source="jira_rd", limit=limit),
                },
            }
        finally:
            page.close()
            browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Search Jira RD issues through the Edge CDP browser session.")
    parser.add_argument("query", nargs="?", help="Text query, for example: USB streaming failure")
    parser.add_argument("--jql", help="Explicit JQL. If provided, it overrides query/project.")
    parser.add_argument("--project", default=DEFAULT_PROJECT, help="Jira project key.")
    parser.add_argument("--cdp-url", default=DEFAULT_CDP_URL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        payload = run_search(args.cdp_url, args.base_url, args.query, args.jql, args.project, args.limit)
    except Exception as exc:
        print(f"Jira search failed: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"JQL: {payload.get('jql', '')}")
    if payload.get("blocked_code"):
        print(payload["blocked_code"])
        return 0
    for idx, item in enumerate(payload.get("results", []), start=1):
        print(f"{idx}. {item['issue_key']} {item.get('summary', '')}")
        print(f"   {item['url']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
