from __future__ import annotations

import asyncio
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mcp.server.fastmcp import Context, FastMCP  # noqa: E402
from mcp.server.session import ServerSession  # noqa: E402

from scripts.case_read_playwright import read_case  # noqa: E402
from scripts.case_search_playwright import run_search as run_case_search  # noqa: E402
from scripts.community_read_playwright import read_article  # noqa: E402
from scripts.community_search_playwright import run_search as run_community_search  # noqa: E402
from scripts.jira_read_playwright import read_issue as read_jira_issue  # noqa: E402
from scripts.jira_search_playwright import DEFAULT_PROJECT as DEFAULT_JIRA_RD_PROJECT  # noqa: E402
from scripts.jira_search_playwright import run_search as run_jira_search  # noqa: E402
from scripts.mcp_budget import (  # noqa: E402
    EARLY_STOP_QUALITY,
    EARLY_STOP_RESULTS,
    MAX_READ_CHARS,
    MAX_READ_MESSAGES,
    MAX_REPLY_SNIPPETS,
    SEARCH_TIME_BUDGET_SEC,
    STALE_QUERY_LIMIT,
    budget_snapshot,
)
from scripts.mcp_session_state import (  # noqa: E402
    add_pending_confirmation,
    append_event,
    load_state,
)
from scripts.mcp_trace import attach_trace, end_span, start_span  # noqa: E402
from scripts.search_utils import (  # noqa: E402
    build_psoc_edge_query_plan,
    build_case_query_variants_from_problem,
    build_community_query_variants,
    derive_search_seed,
    normalize_external_search_query,
    score_community_result,
    score_result_set_quality,
)


DEFAULT_CDP_URL = os.environ.get("IFX_MCP_CDP_URL", "http://127.0.0.1:9222")
DEFAULT_COMMUNITY_BASE_URL = os.environ.get("IFX_COMMUNITY_BASE_URL", "https://community.infineon.com")
DEFAULT_CASE_BASE_URL = os.environ.get("IFX_CASE_BASE_URL", "https://ifxcasemanagement.crm4.dynamics.com")
DEFAULT_CASE_APP_ID = os.environ.get("IFX_CASE_APP_ID", "4d4c3d73-64de-ec11-bb3c-002248810ede")
DEFAULT_JIRA_RD_BASE_URL = os.environ.get("IFX_JIRA_RD_BASE_URL", "https://jirard.intra.infineon.com")
DEFAULT_LOG_LEVEL = os.environ.get("IFX_MCP_LOG_LEVEL", "INFO").upper()

SERVER_INSTRUCTIONS = """
Infineon browser-backed MCP server for PSoC Edge + DeepCraft AI support workflows.

This server is intentionally read-only. It does not modify Community or Case content.
It reuses a real, already-open browser session through CDP so the client can access:
- public Infineon Community pages that block direct fetches with 403
- internal Dynamics Case pages that require an existing logged-in browser session

Preferred usage model:
1. answer from the local PSoC Edge / PSoC 6 knowledge base first
2. trigger Community or Case lookup manually when the engineer decides more field evidence is needed
3. search iteratively: chip/demo + symptom -> add toolchain/framework -> add platform/peripheral keywords
4. summarize external results before using them in the final answer
""".strip()

mcp = FastMCP(
    name="psoc-edge-browser-mcp",
    instructions=SERVER_INSTRUCTIONS,
    json_response=True,
    log_level=DEFAULT_LOG_LEVEL if DEFAULT_LOG_LEVEL in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"} else "INFO",
)


# Cross-call diagnostics/cache for community browsing.
# This stays in-process and resets when MCP server restarts.
_COMMUNITY_SEARCH_COUNTS: dict[str, int] = {}
_COMMUNITY_READ_COUNTS: dict[str, int] = {}
_COMMUNITY_SEARCH_CACHE: dict[str, dict[str, Any]] = {}
_COMMUNITY_READ_CACHE: dict[str, dict[str, Any]] = {}
_COMMUNITY_REPEAT_LIMIT = 3
_COMMUNITY_STALE_VARIANT_LIMIT = STALE_QUERY_LIMIT
_COMMUNITY_SEARCH_TIME_BUDGET_SEC = SEARCH_TIME_BUDGET_SEC
_COMMUNITY_EARLY_STOP_QUALITY = EARLY_STOP_QUALITY
_COMMUNITY_EARLY_STOP_RESULTS = EARLY_STOP_RESULTS


def _normalize_query(value: str | None) -> str:
    if not value:
        return ""
    return normalize_external_search_query(value).lower()


def _normalize_url(value: str | None) -> str:
    if not value:
        return ""
    return value.strip()


def _community_defaults(cdp_url: str | None, base_url: str | None) -> tuple[str, str]:
    return (cdp_url or DEFAULT_CDP_URL, base_url or DEFAULT_COMMUNITY_BASE_URL)


def _case_defaults(cdp_url: str | None, base_url: str | None, app_id: str | None) -> tuple[str, str, str]:
    return (
        cdp_url or DEFAULT_CDP_URL,
        base_url or DEFAULT_CASE_BASE_URL,
        app_id or DEFAULT_CASE_APP_ID,
    )


def _blocked_source(source: str, reason: str, **extra: Any) -> dict[str, Any]:
    return {
        "status": "blocked",
        "source": source,
        "blocked_code": f"MCP_BLOCKED:{source}:{reason}",
        "reason": reason,
        "results": [],
        "diagnostics": {
            "stop_reason": "mcp_blocked",
            **extra,
        },
    }


def _finish_tool_span(span: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    return attach_trace(payload, end_span(span, payload=payload))


def _finish_tool_error(span: dict[str, Any], exc: Exception) -> None:
    end_span(span, error=str(exc))


def _check_cdp_status(cdp_url: str) -> dict[str, Any]:
    version_url = f"{cdp_url.rstrip('/')}/json/version"
    started = time.monotonic()
    try:
        with urllib.request.urlopen(version_url, timeout=3) as response:
            payload = response.read().decode("utf-8", errors="replace")
        elapsed_ms = int((time.monotonic() - started) * 1000)
        return {
            "ok": True,
            "url": version_url,
            "elapsed_ms": elapsed_ms,
            "raw": payload[:1000],
        }
    except (OSError, urllib.error.URLError) as exc:
        elapsed_ms = int((time.monotonic() - started) * 1000)
        return {
            "ok": False,
            "url": version_url,
            "elapsed_ms": elapsed_ms,
            "error": str(exc),
        }


def _community_access_stats_payload() -> dict[str, Any]:
    top_queries = sorted(_COMMUNITY_SEARCH_COUNTS.items(), key=lambda item: (-item[1], item[0]))[:20]
    top_urls = sorted(_COMMUNITY_READ_COUNTS.items(), key=lambda item: (-item[1], item[0]))[:20]
    return {
        "search": {
            "tracked_unique_queries": len(_COMMUNITY_SEARCH_COUNTS),
            "cache_size": len(_COMMUNITY_SEARCH_CACHE),
            "top_queries": [{"query": query, "count": count} for query, count in top_queries],
        },
        "read": {
            "tracked_unique_urls": len(_COMMUNITY_READ_COUNTS),
            "cache_size": len(_COMMUNITY_READ_CACHE),
            "top_urls": [{"url": url, "count": count} for url, count in top_urls],
        },
    }


def _run_community_search_with_variants(
    cdp_url: str,
    base_url: str,
    query: str | None,
    problem_text: str | None,
    limit: int,
    max_queries: int,
) -> dict[str, Any]:
    derived_query = derive_search_seed(query, problem_text=problem_text, mode="community")
    if not derived_query:
        raise ValueError("community_search 需要 query 或 problem_text。")
    query_plan = build_psoc_edge_query_plan(
        problem_text or query or derived_query,
        max_queries=max_queries,
        source_text=problem_text or query or derived_query,
    )

    raw_variants = build_community_query_variants(query, problem_text=problem_text, max_queries=max_queries)
    queries_tried: list[str] = []
    variant_seen: set[str] = set()
    for variant in raw_variants:
        key = _normalize_query(variant)
        if not key or key in variant_seen:
            continue
        variant_seen.add(key)
        queries_tried.append(variant)

    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    page_title = ""
    page_url = ""
    variant_diagnostics: list[dict[str, Any]] = []
    query_errors: list[dict[str, str]] = []
    stale_variants = 0
    started_monotonic = time.monotonic()

    per_query_limit = max(limit, min(limit * 2, 8))
    for variant in queries_tried:
        if time.monotonic() - started_monotonic >= _COMMUNITY_SEARCH_TIME_BUDGET_SEC:
            variant_diagnostics.append({"query": variant, "stopped": "time_budget"})
            break
        before_count = len(seen)
        try:
            payload = run_community_search(cdp_url, variant, per_query_limit, base_url)
            page_title = payload.get("page_title", page_title)
            page_url = payload.get("page_url", page_url)
            variant_diagnostics.append(
                {
                    "query": variant,
                    **payload.get("diagnostics", {}),
                }
            )
            for item in payload.get("results", []):
                url = item.get("url", "")
                if not url or url in seen:
                    continue
                seen.add(url)
                score, reasons = score_community_result(item, derived_query, queries_tried)
                enriched = dict(item)
                enriched["score"] = score
                enriched["match_reasons"] = reasons
                enriched["matched_query"] = variant
                merged.append(enriched)
            if len(seen) == before_count:
                stale_variants += 1
            else:
                stale_variants = 0
            current_quality = score_result_set_quality(merged[:limit], derived_query, queries_tried, url_key="url")
            if len(merged) >= min(limit, _COMMUNITY_EARLY_STOP_RESULTS) and current_quality >= _COMMUNITY_EARLY_STOP_QUALITY:
                variant_diagnostics.append({"query": variant, "stopped": "quality_budget", "quality": current_quality})
                break
            if stale_variants >= _COMMUNITY_STALE_VARIANT_LIMIT and merged:
                variant_diagnostics.append({"query": variant, "stopped": "stale_variants", "stale_variants": stale_variants})
                break
        except Exception as exc:
            query_errors.append({"query": variant, "error": str(exc)})
            variant_diagnostics.append({"query": variant, "error": str(exc)})
            continue

    merged.sort(key=lambda item: (-item.get("score", 0), item.get("title", "")))
    result_quality_score = score_result_set_quality(merged[:limit], derived_query, queries_tried, url_key="url")
    return {
        "query": derived_query,
        "queries_tried": queries_tried,
        "page_title": page_title,
        "page_url": page_url,
        "results": merged[:limit],
        "diagnostics": {
            "variants_before_dedupe": len(raw_variants),
            "variants_after_dedupe": len(queries_tried),
            "unique_urls_collected": len(seen),
            "variant_diagnostics": variant_diagnostics,
            "query_errors": query_errors,
            "query_plan": query_plan,
            "result_quality_score": result_quality_score,
            "stop_reason": "results_found" if merged else ("query_errors_only" if query_errors else "empty_results"),
            "budget": budget_snapshot(
                source="community",
                limit=limit,
                max_queries=max_queries,
                variants_after_dedupe=len(queries_tried),
            ),
        },
    }


@mcp.resource("config://defaults")
def server_defaults() -> dict[str, Any]:
    """Return the server's effective default configuration."""
    return {
        "server_name": "psoc-edge-browser-mcp",
        "mode": "read-only-browser-backed",
        "default_cdp_url": DEFAULT_CDP_URL,
        "community_base_url": DEFAULT_COMMUNITY_BASE_URL,
        "case_base_url": DEFAULT_CASE_BASE_URL,
        "case_app_id": DEFAULT_CASE_APP_ID,
        "notes": [
            "Community and Case access depend on a live browser session opened with remote debugging.",
            "Case reading requires the browser session to already be logged in.",
            "Use local KB first; external search is manual and evidence-oriented.",
        ],
    }


@mcp.resource("policy://external-search")
def external_search_policy() -> str:
    """Return the intended external-search policy for the PSoC Edge + DeepCraft assistant."""
    return (
        "Default to local PSoC Edge / PSoC 6 knowledge base answers. "
        "Use Community/Case search only when the engineer explicitly asks for external evidence or when the local KB is clearly insufficient. "
        "Before external search, compress the real problem into short PSoC Edge or PSoC 6 query variants. "
        "Keep search and read separate: search first, then read selected results, then summarize. "
        "Treat community and case results as field experience, not as silicon specification."
    )


@mcp.prompt(title="PSoC Edge external search plan")
def external_search_plan(user_question: str, mode: str = "community") -> str:
    """Generate a disciplined external-search plan before calling tools."""
    return (
        f"请先把用户问题抽象成检索计划，而不是直接乱搜。\n"
        f"用户问题：{user_question}\n"
        f"优先模式：{mode}\n\n"
        f"要求：\n"
        f"1. 先识别平台词、示例词、ML 框架词、memory/toolchain 词和主症状词。\n"
        f"2. 为 case/community 生成 3~5 个短关键词变体。\n"
        f"3. 先搜最短、最稳定的查询，再根据命中结果调整下一轮关键词。\n"
        f"4. 强制分离 search 和 read：先挑 2~3 条最相关结果，再读正文。\n"
        f"5. 读到结果后先摘要成：问题 / 现象 / 调试过程 / 解决建议 / 未决项。\n"
        f"6. 不要把 case/community 经验直接当作官方规格。"
    )


@mcp.tool()
async def community_search(
    ctx: Context[ServerSession, None],
    query: str | None = None,
    problem_text: str | None = None,
    limit: int = 5,
    max_queries: int = 4,
    cdp_url: str | None = None,
    base_url: str | None = None,
    trace_id: str | None = None,
) -> dict[str, Any]:
    """Search Infineon Community for PSoC Edge / DeepCraft AI field experience through the existing browser session.

    Search returns result cards only. Use `community_read_article` to read one selected thread or KBA body.
    Prefer passing `problem_text` when the user says "search this issue" and the real PSoC Edge / PSoC 6 ML problem only exists in chat context. The server will condense it into short query variants such as `PSoC Edge MTBML model deploy failed` or `PSoC 6 Face ID demo build error`.
    """
    effective_cdp_url, effective_base_url = _community_defaults(cdp_url, base_url)
    derived_query = derive_search_seed(query, problem_text=problem_text, mode="community")
    span = start_span(
        "community_search",
        trace_id=trace_id,
        metadata={"query": derived_query, "limit": limit, "max_queries": max_queries},
    )
    try:
        query_key = _normalize_query(derived_query)
        if query_key:
            _COMMUNITY_SEARCH_COUNTS[query_key] = _COMMUNITY_SEARCH_COUNTS.get(query_key, 0) + 1
        search_repeat_count = _COMMUNITY_SEARCH_COUNTS.get(query_key, 0)
        await ctx.info(f"community_search: query={derived_query!r}, limit={limit}, max_queries={max_queries}")
        if query_key and query_key in _COMMUNITY_SEARCH_CACHE and search_repeat_count > _COMMUNITY_REPEAT_LIMIT:
            cached = dict(_COMMUNITY_SEARCH_CACHE[query_key])
            cached["diagnostics"] = {
                **cached.get("diagnostics", {}),
                "cache_hit": True,
                "repeat_limit_hit": True,
                "normalized_query": query_key,
                "query_repeat_count": search_repeat_count,
                "tracked_unique_queries": len(_COMMUNITY_SEARCH_COUNTS),
            }
            return _finish_tool_span(span, cached)
        payload = await asyncio.to_thread(
            _run_community_search_with_variants,
            effective_cdp_url,
            effective_base_url,
            query,
            problem_text,
            int(limit),
            int(max_queries),
        )
        payload["diagnostics"] = {
            **payload.get("diagnostics", {}),
            "cache_hit": False,
            "repeat_limit_hit": False,
            "normalized_query": query_key,
            "query_repeat_count": search_repeat_count,
            "tracked_unique_queries": len(_COMMUNITY_SEARCH_COUNTS),
        }
        if query_key:
            _COMMUNITY_SEARCH_CACHE[query_key] = payload
        return _finish_tool_span(span, payload)
    except Exception as exc:
        _finish_tool_error(span, exc)
        raise


@mcp.tool()
async def community_read_article(
    url: str,
    ctx: Context[ServerSession, None],
    cdp_url: str | None = None,
    reply_offset: int = 0,
    reply_limit: int = MAX_REPLY_SNIPPETS,
    max_body_chars: int = MAX_READ_CHARS,
    include_raw_excerpt: bool = False,
    trace_id: str | None = None,
) -> dict[str, Any]:
    """Read one selected PSoC Edge / DeepCraft related Community thread or KBA body through the existing browser session."""
    effective_cdp_url, _ = _community_defaults(cdp_url, None)
    normalized_url = _normalize_url(url)
    span = start_span(
        "community_read_article",
        trace_id=trace_id,
        metadata={
            "url": normalized_url,
            "reply_offset": reply_offset,
            "reply_limit": reply_limit,
            "max_body_chars": max_body_chars,
            "include_raw_excerpt": include_raw_excerpt,
        },
    )
    try:
        if normalized_url:
            _COMMUNITY_READ_COUNTS[normalized_url] = _COMMUNITY_READ_COUNTS.get(normalized_url, 0) + 1
        read_count = _COMMUNITY_READ_COUNTS.get(normalized_url, 0)
        cache_key = f"{normalized_url}|{reply_offset}|{reply_limit}|{max_body_chars}|{include_raw_excerpt}"

        await ctx.info(f"community_read_article: url={url} repeat_count={read_count}")

        if normalized_url and cache_key in _COMMUNITY_READ_CACHE:
            cached = dict(_COMMUNITY_READ_CACHE[cache_key])
            cached["diagnostics"] = {
                **cached.get("diagnostics", {}),
                "cache_hit": True,
                "repeat_limit_hit": read_count > _COMMUNITY_REPEAT_LIMIT,
                "read_count_for_url": read_count,
                "tracked_unique_urls": len(_COMMUNITY_READ_COUNTS),
            }
            return _finish_tool_span(span, cached)

        payload = await asyncio.to_thread(
            read_article,
            effective_cdp_url,
            url,
            int(reply_offset),
            int(reply_limit) if reply_limit else None,
            int(max_body_chars) if max_body_chars else None,
            bool(include_raw_excerpt),
        )
        payload["diagnostics"] = {
            **payload.get("diagnostics", {}),
            "cache_hit": False,
            "repeat_limit_hit": False,
            "read_count_for_url": read_count,
            "tracked_unique_urls": len(_COMMUNITY_READ_COUNTS),
        }
        if normalized_url:
            _COMMUNITY_READ_CACHE[cache_key] = payload
        return _finish_tool_span(span, payload)
    except Exception as exc:
        _finish_tool_error(span, exc)
        raise


@mcp.tool()
async def community_access_stats() -> dict[str, Any]:
    """Return in-process community search/read repetition statistics for debugging tool behavior."""
    return _community_access_stats_payload()


@mcp.tool()
async def get_mcp_status(cdp_url: str | None = None, trace_id: str | None = None) -> dict[str, Any]:
    """Return current browser-backed MCP capability and CDP health status."""
    effective_cdp_url = cdp_url or DEFAULT_CDP_URL
    span = start_span("get_mcp_status", trace_id=trace_id, metadata={"cdp_url": effective_cdp_url})
    cdp_status = await asyncio.to_thread(_check_cdp_status, effective_cdp_url)
    payload = {
        "server_name": "psoc-edge-browser-mcp",
        "mode": "read-only-browser-backed",
        "cdp": cdp_status,
        "sources": {
            "community": {
                "status": "available" if cdp_status["ok"] else "blocked",
                "blocked_code": None if cdp_status["ok"] else "MCP_BLOCKED:community:browser_session_unavailable",
                "tools": ["community_search", "community_read_article"],
            },
            "case": {
                "status": "session_required" if cdp_status["ok"] else "blocked",
                "blocked_code": None if cdp_status["ok"] else "MCP_BLOCKED:case:browser_session_unavailable",
                "tools": ["case_search", "case_read"],
                "note": "Case tools also require an already logged-in Dynamics session.",
            },
            "jira": {
                "status": "session_required" if cdp_status["ok"] else "blocked",
                "blocked_code": None if cdp_status["ok"] else "MCP_BLOCKED:jira:browser_session_unavailable",
                "tools": ["jira_search", "jira_read_issue"],
                "note": "Only Jira RD is wired in this workspace. Project browsing permission is still required.",
            },
            "internal-docs": {
                "status": "blocked",
                "blocked_code": "MCP_BLOCKED:internal-docs:not_configured",
                "tools": ["internal_docs_search", "internal_docs_read"],
            },
        },
        "diagnostics": {
            "default_cdp_url": DEFAULT_CDP_URL,
            "community_base_url": DEFAULT_COMMUNITY_BASE_URL,
            "case_base_url": DEFAULT_CASE_BASE_URL,
            "jira_rd_base_url": DEFAULT_JIRA_RD_BASE_URL,
            "budget": budget_snapshot(source="browser-mcp"),
        },
    }
    return _finish_tool_span(span, payload)


@mcp.tool()
async def get_access_stats(trace_id: str | None = None) -> dict[str, Any]:
    """Return access counters, cache sizes, and configured source capability status."""
    span = start_span("get_access_stats", trace_id=trace_id)
    payload = {
        "community": _community_access_stats_payload(),
        "case": {
            "note": "Case search/read diagnostics are returned per tool call; no process-wide case cache is maintained.",
        },
        "jira": {
            "mode": "jira-rd-browser-backed",
            "base_url": DEFAULT_JIRA_RD_BASE_URL,
            "default_project": DEFAULT_JIRA_RD_PROJECT,
            "note": "Jira RD search/read diagnostics are returned per tool call; DC/iTrack/GCCT are not wired.",
        },
        "unconfigured_sources": {
            "internal-docs": "MCP_BLOCKED:internal-docs:not_configured",
        },
    }
    return _finish_tool_span(span, payload)


@mcp.tool()
async def jira_search(
    ctx: Context[ServerSession, None],
    query: str | None = None,
    issue_key: str | None = None,
    jql: str | None = None,
    project: str = DEFAULT_JIRA_RD_PROJECT,
    limit: int = 10,
    cdp_url: str | None = None,
    base_url: str | None = None,
    trace_id: str | None = None,
) -> dict[str, Any]:
    """Search Jira RD issues through the Edge CDP browser session.

    Only Jira RD is wired in this workspace. Use project-specific JQL whenever possible.
    """
    effective_cdp_url = cdp_url or DEFAULT_CDP_URL
    effective_base_url = base_url or DEFAULT_JIRA_RD_BASE_URL
    if issue_key and not jql and not query:
        jql = f'issuekey = "{issue_key}"'
    span = start_span(
        "jira_search",
        trace_id=trace_id,
        metadata={"query": query, "issue_key": issue_key, "jql": jql, "project": project, "limit": limit},
    )
    try:
        await ctx.info(f"jira_search: project={project!r}, query={query!r}, issue_key={issue_key!r}, limit={limit}")
        payload = await asyncio.to_thread(
            run_jira_search,
            effective_cdp_url,
            effective_base_url,
            query,
            jql,
            project,
            int(limit),
        )
        return _finish_tool_span(span, payload)
    except Exception as exc:
        _finish_tool_error(span, exc)
        raise


@mcp.tool()
async def jira_read_issue(
    ctx: Context[ServerSession, None],
    issue_key: str | None = None,
    url: str | None = None,
    comment_offset: int = 0,
    comment_limit: int = MAX_READ_MESSAGES,
    max_body_chars: int = MAX_READ_CHARS,
    cdp_url: str | None = None,
    base_url: str | None = None,
    trace_id: str | None = None,
) -> dict[str, Any]:
    """Read one Jira RD issue by issue key or URL and return structured evidence."""
    target = issue_key or url
    if not target:
        raise ValueError("jira_read_issue requires issue_key or url.")
    effective_cdp_url = cdp_url or DEFAULT_CDP_URL
    effective_base_url = base_url or DEFAULT_JIRA_RD_BASE_URL
    span = start_span(
        "jira_read_issue",
        trace_id=trace_id,
        metadata={
            "issue_key": issue_key,
            "url": url,
            "comment_offset": comment_offset,
            "comment_limit": comment_limit,
            "max_body_chars": max_body_chars,
        },
    )
    try:
        await ctx.info(f"jira_read_issue: target={target!r}, comment_limit={comment_limit}")
        payload = await asyncio.to_thread(
            read_jira_issue,
            effective_cdp_url,
            effective_base_url,
            target,
            int(comment_offset),
            int(comment_limit) if comment_limit else MAX_READ_MESSAGES,
            int(max_body_chars) if max_body_chars else MAX_READ_CHARS,
        )
        return _finish_tool_span(span, payload)
    except Exception as exc:
        _finish_tool_error(span, exc)
        raise


@mcp.tool()
async def internal_docs_search(query: str | None = None, doc_id: str | None = None, trace_id: str | None = None) -> dict[str, Any]:
    """Return an explicit blocked response for internal-docs search until that source is configured."""
    span = start_span("internal_docs_search", trace_id=trace_id, metadata={"query": query, "doc_id": doc_id})
    payload = _blocked_source("internal-docs", "not_configured", query=query, doc_id=doc_id)
    return _finish_tool_span(span, payload)


@mcp.tool()
async def internal_docs_read(target: str | None = None, url: str | None = None, trace_id: str | None = None) -> dict[str, Any]:
    """Return an explicit blocked response for internal-docs reads until that source is configured."""
    span = start_span("internal_docs_read", trace_id=trace_id, metadata={"target": target, "url": url})
    payload = _blocked_source("internal-docs", "not_configured", target=target, url=url)
    return _finish_tool_span(span, payload)


@mcp.tool()
async def case_search(
    ctx: Context[ServerSession, None],
    query: str | None = None,
    problem_text: str | None = None,
    limit: int = 5,
    max_queries: int = 4,
    cdp_url: str | None = None,
    base_url: str | None = None,
    app_id: str | None = None,
    trace_id: str | None = None,
) -> dict[str, Any]:
    """Search Dynamics cases for PSoC Edge / DeepCraft AI issues with keyword expansion and result scoring.

    Search returns result cards only. Use `case_read` to read one selected case.
    Prefer passing `problem_text` when the user's real PSoC Edge / PSoC 6 ML issue is in chat context rather than already condensed into a short keyword query.
    """
    effective_cdp_url, effective_base_url, effective_app_id = _case_defaults(cdp_url, base_url, app_id)
    derived_query = derive_search_seed(query, problem_text=problem_text, mode="case")
    if not derived_query:
        raise ValueError("case_search 需要 query 或 problem_text。")
    span = start_span(
        "case_search",
        trace_id=trace_id,
        metadata={"query": derived_query, "limit": limit, "max_queries": max_queries},
    )
    try:
        await ctx.info(f"case_search: query={derived_query!r}, limit={limit}, max_queries={max_queries}")
        payload = await asyncio.to_thread(
            run_case_search,
            effective_cdp_url,
            effective_base_url,
            effective_app_id,
            derived_query,
            int(limit),
            problem_text,
            int(max_queries),
        )
        return _finish_tool_span(span, payload)
    except Exception as exc:
        _finish_tool_error(span, exc)
        raise


@mcp.tool()
async def case_read(
    ctx: Context[ServerSession, None],
    target: str | None = None,
    query: str | None = None,
    problem_text: str | None = None,
    pick: int = 1,
    cdp_url: str | None = None,
    base_url: str | None = None,
    app_id: str | None = None,
    message_offset: int = 0,
    message_limit: int = MAX_READ_MESSAGES,
    max_body_chars: int = MAX_READ_CHARS,
    include_raw_text: bool = False,
    trace_id: str | None = None,
) -> dict[str, Any]:
    """Read one PSoC Edge / DeepCraft AI case by URL/ID/case number or by search query and return a structured summary.

    If only chat context is available, pass `problem_text`; the server will derive a short
    search query before resolving the case result.
    """
    effective_cdp_url, effective_base_url, effective_app_id = _case_defaults(cdp_url, base_url, app_id)
    span = start_span(
        "case_read",
        trace_id=trace_id,
        metadata={
            "target": target,
            "query": query,
            "pick": pick,
            "message_offset": message_offset,
            "message_limit": message_limit,
            "max_body_chars": max_body_chars,
            "include_raw_text": include_raw_text,
        },
    )
    try:
        if target:
            await ctx.info(f"case_read: target={target!r}")
        else:
            query = derive_search_seed(query, problem_text=problem_text, mode="case")
            if not query:
                raise ValueError("case_read 需要 target，或至少提供 query / problem_text。")
            await ctx.info(f"case_read: query={query!r}, pick={pick}")
        payload = await asyncio.to_thread(
            read_case,
            effective_cdp_url,
            effective_base_url,
            effective_app_id,
            target,
            query,
            int(pick),
            int(message_offset),
            int(message_limit) if message_limit else None,
            int(max_body_chars) if max_body_chars else None,
            bool(include_raw_text),
        )
        return _finish_tool_span(span, payload)
    except Exception as exc:
        _finish_tool_error(span, exc)
        raise


@mcp.tool()
async def get_browser_budget(trace_id: str | None = None) -> dict[str, Any]:
    """Return effective browser automation budgets and environment overrides."""
    span = start_span("get_browser_budget", trace_id=trace_id)
    payload = {"budget": budget_snapshot(source="browser-mcp")}
    return _finish_tool_span(span, payload)


@mcp.tool()
async def load_investigation_state(session_id: str, trace_id: str | None = None) -> dict[str, Any]:
    """Load persisted investigation state by session id."""
    span = start_span("load_investigation_state", trace_id=trace_id, metadata={"session_id": session_id})
    payload = load_state(session_id)
    return _finish_tool_span(span, payload)


@mcp.tool()
async def append_investigation_event(session_id: str, event_type: str, payload: dict[str, Any] | None = None, trace_id: str | None = None) -> dict[str, Any]:
    """Append a structured event to an investigation session for resumability."""
    span = start_span("append_investigation_event", trace_id=trace_id, metadata={"session_id": session_id, "event_type": event_type})
    path = append_event(session_id, event_type, payload or {})
    result = {"status": "saved", "session_id": session_id, "state_path": str(path.relative_to(ROOT))}
    return _finish_tool_span(span, result)


@mcp.tool()
async def request_human_confirmation(session_id: str, reason: str, payload: dict[str, Any] | None = None, trace_id: str | None = None) -> dict[str, Any]:
    """Persist a pending human confirmation checkpoint for reports or knowledge backfill."""
    span = start_span("request_human_confirmation", trace_id=trace_id, metadata={"session_id": session_id, "reason": reason})
    path = add_pending_confirmation(session_id, reason, payload or {})
    result = {"status": "pending_confirmation", "session_id": session_id, "reason": reason, "state_path": str(path.relative_to(ROOT))}
    return _finish_tool_span(span, result)


def main() -> int:
    mcp.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
