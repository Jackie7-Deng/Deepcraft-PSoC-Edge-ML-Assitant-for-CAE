from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.mcp_budget import MAX_READ_CHARS, MAX_READ_MESSAGES, budget_snapshot  # noqa: E402


DEFAULT_CDP_URL = "http://127.0.0.1:9222"
DEFAULT_BASE_URL = "https://jirard.intra.infineon.com"
ISSUE_KEY_RE = re.compile(r"[A-Z][A-Z0-9_]+-\d+")


def normalize(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def pick_context(browser):
    if browser.contexts:
        return browser.contexts[0]
    raise RuntimeError("No browser context found. Start Edge with CDP port 9222 first.")


def issue_key_from_target(target: str) -> str:
    match = ISSUE_KEY_RE.search(target or "")
    if not match:
        raise ValueError("Provide a Jira issue key or a Jira issue URL.")
    return match.group(0)


def build_issue_url(base_url: str, issue_key: str) -> str:
    return f"{base_url.rstrip('/')}/browse/{issue_key}"


def looks_like_login_or_denied(body: str, url: str) -> str:
    body_low = (body or "").lower()
    url_low = (url or "").lower()
    if "skip to main content" in body_low and (" add comment" in body_low or "details type:" in body_low):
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


def text_by_selector(page, selector: str) -> str:
    locator = page.locator(selector).first
    try:
        if locator.count() > 0:
            return normalize(locator.inner_text(timeout=3000))
    except Exception:
        return ""
    return ""


def truncate(text: str, max_chars: int | None) -> str:
    if max_chars is None or max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def extract_comments(page, offset: int, limit: int, max_chars: int) -> tuple[list[dict[str, str]], int]:
    comments = page.evaluate(
        """
        () => {
          const norm = (value) => (value || '').replace(/\\s+/g, ' ').trim();
          return Array.from(document.querySelectorAll('.activity-comment, .issue-data-block.activity-comment')).map((el) => {
            const id = el.id || '';
            const text = norm(el.innerText || el.textContent || '');
            const author = norm(el.querySelector('.user-hover, .author, a[href*="ViewProfile"]')?.innerText || '');
            const created = norm(el.querySelector('time')?.getAttribute('datetime') || el.querySelector('time')?.innerText || '');
            return {id, author, created, text};
          }).filter((item) => item.text);
        }
        """
    )
    start = max(0, offset)
    selected = comments[start : start + max(0, limit)]
    out: list[dict[str, str]] = []
    for item in selected:
        out.append(
            {
                "id": str(item.get("id", "")),
                "author": str(item.get("author", "")),
                "created": str(item.get("created", "")),
                "body": truncate(str(item.get("text", "")), max_chars),
            }
        )
    return out, len(comments)


def extract_issue(page, comment_offset: int, comment_limit: int, max_body_chars: int) -> dict[str, Any]:
    issue_key = text_by_selector(page, "#key-val")
    summary = text_by_selector(page, "#summary-val")
    description = text_by_selector(page, "#description-val")
    comments, total_comments = extract_comments(page, comment_offset, comment_limit, max_body_chars)
    fields = {
        "issue_key": issue_key,
        "summary": summary,
        "issue_type": text_by_selector(page, "#type-val"),
        "resolution": text_by_selector(page, "#resolution-val"),
        "priority": text_by_selector(page, "#priority-val"),
        "assignee": text_by_selector(page, "#assignee-val"),
        "reporter": text_by_selector(page, "#reporter-val"),
        "created": text_by_selector(page, "#created-val"),
        "updated": text_by_selector(page, "#updated-val"),
        "description": truncate(description, max_body_chars),
        "comments": comments,
        "pagination": {
            "comment_offset": max(0, comment_offset),
            "comment_limit": comment_limit,
            "comment_count_returned": len(comments),
            "comment_count_total": total_comments,
            "has_more_comments": max(0, comment_offset) + len(comments) < total_comments,
            "max_body_chars": max_body_chars,
        },
    }
    return fields


def read_issue(
    cdp_url: str,
    base_url: str,
    target: str,
    comment_offset: int = 0,
    comment_limit: int = MAX_READ_MESSAGES,
    max_body_chars: int = MAX_READ_CHARS,
) -> dict[str, Any]:
    started = time.perf_counter()
    issue_key = issue_key_from_target(target)
    issue_url = build_issue_url(base_url, issue_key)
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(cdp_url)
        context = pick_context(browser)
        page = context.new_page()
        try:
            page.goto(issue_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(8000)
            body = page.locator("body").inner_text(timeout=15000)
            blocked_reason = looks_like_login_or_denied(body, page.url)
            if blocked_reason:
                return {
                    "status": "blocked",
                    "source": "jira",
                    "blocked_code": f"MCP_BLOCKED:jira:{blocked_reason}",
                    "issue_key": issue_key,
                    "url": issue_url,
                    "comments": [],
                    "diagnostics": {
                        "elapsed_ms": int((time.perf_counter() - started) * 1000),
                        "stop_reason": "mcp_blocked",
                        "budget": budget_snapshot(source="jira_rd_read", comment_limit=comment_limit, max_body_chars=max_body_chars),
                    },
                }
            payload = extract_issue(page, comment_offset, comment_limit, max_body_chars)
            payload.update(
                {
                    "status": "ok",
                    "source": "jira",
                    "url": page.url,
                    "page_title": page.title(),
                    "diagnostics": {
                        "elapsed_ms": int((time.perf_counter() - started) * 1000),
                        "stop_reason": "issue_read",
                        "budget": budget_snapshot(source="jira_rd_read", comment_limit=comment_limit, max_body_chars=max_body_chars),
                    },
                }
            )
            return payload
        finally:
            page.close()
            browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Read a Jira RD issue through the Edge CDP browser session.")
    parser.add_argument("target", help="Jira issue key or URL.")
    parser.add_argument("--cdp-url", default=DEFAULT_CDP_URL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--comment-offset", type=int, default=0)
    parser.add_argument("--comment-limit", type=int, default=MAX_READ_MESSAGES)
    parser.add_argument("--message-limit", dest="comment_limit", type=int, help="Alias for --comment-limit.")
    parser.add_argument("--max-body-chars", type=int, default=MAX_READ_CHARS)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        payload = read_issue(args.cdp_url, args.base_url, args.target, args.comment_offset, args.comment_limit, args.max_body_chars)
    except Exception as exc:
        print(f"Jira read failed: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if payload.get("blocked_code"):
        print(payload["blocked_code"])
        return 0
    print(f"{payload.get('issue_key')}: {payload.get('summary')}")
    print(f"status: {payload.get('status')} resolution: {payload.get('resolution')}")
    print(f"url: {payload.get('url')}")
    if payload.get("description"):
        print(payload["description"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
