"""Grounded Groq LLM executive summary in simple words for HTML reports, emails, and UI."""
from __future__ import annotations

import logging
import re
from typing import Any

from groq import Groq

from src.executor.playwright_runner import ExecutionItemResult
from src.utils.config import get_groq_api_key, get_groq_model

logger = logging.getLogger(__name__)


def _fallback_simple_summary(results: list[ExecutionItemResult]) -> str:
    total = len(results)
    passed = [r for r in results if r.status == "passed"]
    failed = [r for r in results if r.status == "failed"]
    flaky = [r for r in results if r.status == "flaky"]
    lines = [
        f"Out of {total} test(s) run, {len(passed)} passed, {len(failed)} failed, and {len(flaky)} were flaky (passed after retrying)."
    ]
    if failed:
        lines.append("Failed items: " + ", ".join(r.item_id for r in failed[:5]) + ".")
    if flaky:
        lines.append("Flaky items: " + ", ".join(r.item_id for r in flaky[:5]) + ".")
    return " ".join(lines)


def _is_grounded(summary_text: str, results: list[ExecutionItemResult]) -> bool:
    known_ids = {r.item_id for r in results}
    cited_tests = set(re.findall(r"\btest_[a-z0-9_]+\b", summary_text))
    cited_jira = set(re.findall(r"\bTTADEMO-\d+\b", summary_text))
    if (cited_tests - known_ids) or (cited_jira - known_ids):
        return False
    return True


def generate_consolidated_summary(
    results: list[ExecutionItemResult],
    source_mode: str,
    groq_client: Groq | None = None,
) -> str:
    """Generate a simple, stakeholder-friendly AI summary strictly grounded in run results."""
    if not results:
        return "No test cases were executed in this run."

    client = groq_client
    if client is None:
        key = get_groq_api_key()
        if key:
            client = Groq(api_key=key)

    if client is None:
        return _fallback_simple_summary(results)

    total = len(results)
    passed = sum(1 for r in results if r.status == "passed")
    failed = sum(1 for r in results if r.status == "failed")
    flaky = sum(1 for r in results if r.status == "flaky")

    details: list[str] = []
    for r in results[:25]:
        err = (r.error or "").splitlines()[-1][:180] if r.error else ""
        details.append(
            f"- {r.item_id} ({r.title}): status={r.status}, duration={r.duration_ms}ms"
            + (f", error={err}" if err else "")
        )

    system_msg = (
        "You are a helpful QA Lead summarizing test results in simple, plain English for non-technical stakeholders. "
        "STRICT ANTI-HALLUCINATION RULE: Only mention exact test IDs, counts, and failures listed below. "
        "Never invent test IDs, bugs, or causes not shown in the errors."
    )
    prompt = (
        f"Source Mode: {source_mode}\n"
        f"Exact Totals: Total={total}, Passed={passed}, Failed={failed}, Flaky={flaky}.\n\n"
        "Write a clear 3-4 sentence summary in simple words explaining what ran, what passed, "
        "what failed or was flaky (and why based strictly on the error), and what to check next.\n\n"
        "Results:\n" + "\n".join(details)
    )

    try:
        resp = client.chat.completions.create(
            model=get_groq_model(),
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=500,
        )
        text = (resp.choices[0].message.content or "").strip()
        if not text or not _is_grounded(text, results):
            return _fallback_simple_summary(results)
        return text
    except Exception as exc:
        logger.warning("AI summary fallback triggered: %s", type(exc).__name__)
        return _fallback_simple_summary(results)
