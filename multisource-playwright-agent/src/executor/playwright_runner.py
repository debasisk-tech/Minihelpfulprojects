"""Playwright Python execution engine (parallel async AI plans + pytest-xdist existing tests)."""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.async_api import Page, async_playwright
from pydantic import BaseModel, Field

from src.orchestrator.langchain_planner import PlaywrightAction, TestExecutionPlan
from src.utils.config import BASE_URL, DEMO_PASSWORD, PLAYWRIGHT_CHANNEL, PROJECT_ROOT, REPORTS_DIR


class ExecutionItemResult(BaseModel):
    item_id: str
    source_type: str
    title: str
    status: str  # passed | failed | flaky
    duration_ms: float
    screenshots: list[str] = Field(default_factory=list)
    logs: list[str] = Field(default_factory=list)
    error: str = ""
    used_llm: bool = False


def _slug(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", text).strip("_")[:60] or "item"


async def _launch_browser(pw, headed: bool, slowmo: int):
    channels = [PLAYWRIGHT_CHANNEL] if PLAYWRIGHT_CHANNEL else [None, "msedge", "chrome"]
    last_exc: Exception | None = None
    for ch in channels:
        br = None
        try:
            kw: dict[str, Any] = {
                "headless": not headed,
                "slow_mo": slowmo,
                "args": ["--disable-gpu", "--disable-dev-shm-usage"],
            }
            if ch:
                kw["channel"] = ch
            br = await pw.chromium.launch(**kw)
            # Probe new_page() so renderer crashes (e.g. Windows App Control) trigger fallback to msedge/chrome.
            probe_ctx = await br.new_context()
            await probe_ctx.new_page()
            await probe_ctx.close()
            return br
        except Exception as exc:
            last_exc = exc
            if br is not None:
                try:
                    await br.close()
                except Exception:
                    pass
            msg = str(exc)
            if "Application Control" not in msg and "0x11C7" not in msg and "Target crashed" not in msg:
                raise
    raise last_exc or RuntimeError("Failed to launch Playwright browser.")


async def _run_step(page: Page, step: PlaywrightAction, logs: list[str]) -> None:
    act = step.action
    tgt = step.target.strip()
    val = step.value.strip()

    if act == "open_login":
        await page.goto(f"{BASE_URL}index.html", wait_until="domcontentloaded")
    elif act == "open_path":
        await page.goto(f"{BASE_URL}{tgt.lstrip('/')}", wait_until="domcontentloaded")
    elif act == "login":
        user = tgt or "standard_user"
        if val == "expect_fail":
            await page.evaluate(
                "() => { document.getElementById('user-name').removeAttribute('required'); "
                "document.getElementById('password').removeAttribute('required'); }"
            )
        await page.fill('[data-test="username"]', user)
        await page.fill('[data-test="password"]', DEMO_PASSWORD)
        await page.click('[data-test="login-button"]')
        if val != "expect_fail":
            await page.wait_for_url(re.compile(r".*/inventory(\.html)?$"), timeout=10000)
    elif act == "sort_products":
        await page.select_option("#product-sort-container", val or "az")
    elif act == "add_to_cart":
        await page.click(f'[data-test="add-to-cart-{tgt or "tta-practice-backpack"}"]')
    elif act == "remove_from_cart":
        await page.click(f'[data-test="remove-{tgt or "tta-practice-backpack"}"]')
    elif act == "open_product_detail":
        await page.goto(f"{BASE_URL}inventory-item.html?id={tgt or 'tta-fleece-jacket'}", wait_until="domcontentloaded")
    elif act == "open_cart":
        await page.click('[data-test="shopping-cart-link"]')
        await page.wait_for_url(re.compile(r".*/cart(\.html)?$"))
    elif act == "proceed_to_checkout":
        await page.click('[data-test="checkout"]')
        await page.wait_for_url(re.compile(r".*/checkout-step-one(\.html)?$"))
    elif act == "fill_checkout_step_one":
        if "checkout-step-two" in page.url:
            logs.append("OK: fill_checkout_step_one (already on step two)")
            return
        if "|" in tgt:
            parts = (tgt.split("|") + ["", "", ""])[:3]
        elif val == "bypass_required":
            parts = ["", "", ""]
        else:
            parts = ["Debasis", "Tester", "560001"]
        if val == "bypass_required":
            await page.evaluate(
                "() => { document.querySelectorAll('#checkout-form input').forEach(el => el.removeAttribute('required')); }"
            )
        await page.fill("#first-name", parts[0])
        await page.fill("#last-name", parts[1])
        await page.fill("#postal-code", parts[2])
        await page.click('[data-test="continue"]')
    elif act == "finish_checkout":
        await page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
        await page.click('[data-test="finish"]')
        await page.wait_for_url(re.compile(r".*/checkout-complete(\.html)?$"))
    elif act == "cancel_checkout":
        await page.click('[data-test="cancel"]')
        await page.wait_for_url(re.compile(r".*/cart(\.html)?$"))
    elif act == "reset_app_state":
        await page.click('[data-test="open-menu"]')
        await page.click('[data-test="reset-sidebar-link"]')
    elif act == "logout":
        await page.click('[data-test="open-menu"]')
        await page.click('[data-test="logout-sidebar-link"]')
        await page.wait_for_url(re.compile(r".*/ttacart/?(index\.html)?$"))
    elif act == "reload_page":
        await page.reload(wait_until="domcontentloaded")
    elif act == "assert_url_contains":
        assert val in page.url, f"Expected '{val}' in URL '{page.url}'"
    elif act == "assert_url_not_contains":
        assert val not in page.url, f"Did not expect '{val}' in URL '{page.url}'"
    elif act == "assert_text_visible":
        body = await page.locator("body").inner_text()
        assert val.lower() in body.lower(), f"Expected text '{val}' not found on page."
    elif act == "assert_cart_count":
        badge = page.locator('[data-test="shopping-cart-badge"]')
        cnt = int((await badge.inner_text()).strip()) if await badge.count() else 0
        expected = int(val or "0")
        assert cnt == expected, f"Expected cart count {expected}, got {cnt}"
    elif act == "assert_cart_empty":
        assert await page.locator('[data-test="cart-empty"]').is_visible(), "Expected empty cart message."
    elif act == "assert_product_count":
        cnt = await page.locator('[data-test="inventory-item"]').count()
        expected = int(val or "6")
        assert cnt == expected, f"Expected {expected} products, got {cnt}"
    elif act in ("assert_sorted_az", "assert_sorted_za"):
        names = [n.strip() for n in await page.locator('[data-test="inventory-item-name"]').all_inner_texts()]
        exp = sorted(names, reverse=(act == "assert_sorted_za"))
        assert names == exp, f"Sort mismatch: {names} != {exp}"
    elif act in ("assert_sorted_lohi", "assert_sorted_hilo"):
        raw = await page.locator('[data-test="inventory-item-price"]').all_inner_texts()
        prices = [float(p.strip().replace("$", "")) for p in raw]
        exp = sorted(prices, reverse=(act == "assert_sorted_hilo"))
        assert prices == exp, f"Price sort mismatch: {prices} != {exp}"
    elif act == "assert_tax_math":
        await page.wait_for_url(re.compile(r".*/checkout-step-two(\.html)?$"))
        sub = float((await page.locator('[data-test="subtotal-label"]').inner_text()).split("$")[-1])
        tax = float((await page.locator('[data-test="tax-label"]').inner_text()).split("$")[-1])
        tot = float((await page.locator('[data-test="total-label"]').inner_text()).split("$")[-1])
        exp_tax = round(sub * 0.08, 2)
        assert abs(tax - exp_tax) <= 0.01 and abs(tot - (sub + tax)) <= 0.01, f"Tax math mismatch: sub={sub}, tax={tax}, tot={tot}"
    elif act == "assert_svg_matches_standard":
        if "inventory" not in page.url:
            await page.goto(f"{BASE_URL}index.html", wait_until="domcontentloaded")
            await page.fill('[data-test="username"]', "problem_user")
            await page.fill('[data-test="password"]', DEMO_PASSWORD)
            await page.click('[data-test="login-button"]')
            await page.wait_for_url(re.compile(r".*/inventory(\.html)?$"))
        prob_svg = await page.locator('[data-test="inventory-item"] .item-img').first.inner_html()
        await page.click('[data-test="open-menu"]')
        await page.click('[data-test="logout-sidebar-link"]')
        await page.fill('[data-test="username"]', "standard_user")
        await page.fill('[data-test="password"]', DEMO_PASSWORD)
        await page.click('[data-test="login-button"]')
        await page.wait_for_url(re.compile(r".*/inventory(\.html)?$"))
        std_svg = await page.locator('[data-test="inventory-item"] .item-img').first.inner_html()
        assert prob_svg == std_svg, "Product SVG does not match standard_user SVG."
    elif act == "assert_login_under_ms":
        user = tgt or "performance_glitch_user"
        budget = float(val or "2000")
        await page.fill('[data-test="username"]', user)
        await page.fill('[data-test="password"]', DEMO_PASSWORD)
        t0 = time.perf_counter()
        await page.click('[data-test="login-button"]')
        await page.wait_for_url(re.compile(r".*/inventory(\.html)?$"), timeout=10000)
        elapsed = round((time.perf_counter() - t0) * 1000.0, 1)
        logs.append(f"Login duration for {user}: {elapsed} ms (budget {budget} ms)")
        assert elapsed < budget, f"SLA breach: {user} login took {elapsed} ms (> {budget} ms)"
    elif act == "assert_no_visual_regression_class":
        cls = (await page.locator("body").get_attribute("class")) or ""
        assert "visual-user" not in cls, f"Detected visual-user regression class on body: {cls}"
    elif act == "assert_password_not_in_dom":
        body = await page.locator("body").inner_text()
        assert DEMO_PASSWORD not in body, "Sensitive demo password is exposed in login DOM."
    logs.append(f"OK: {act} ({tgt or val or '-'})")


async def _execute_one_plan(
    browser,
    plan: TestExecutionPlan,
    shot_dir: Path,
    page_lock: asyncio.Lock,
) -> ExecutionItemResult:
    t0 = time.perf_counter()
    shots: list[str] = []
    logs: list[str] = []
    ctx = None
    page = None
    slug = _slug(plan.source_id)

    try:
        async with page_lock:
            ctx = await browser.new_context(viewport={"width": 1366, "height": 840})
            ctx.set_default_timeout(10000)
            page = await ctx.new_page()

        for idx, step in enumerate(plan.steps, start=1):
            await _run_step(page, step, logs)
            if idx == len(plan.steps) or step.action in ("login", "sort_products", "open_cart", "finish_checkout"):
                out = shot_dir / f"{slug}__step{idx:02d}_{step.action}.png"
                await page.screenshot(path=str(out))
                shots.append(str(out))
        status = "passed"
        error = ""
    except Exception as exc:
        status = "failed"
        error = f"{type(exc).__name__}: {exc}"
        logs.append(f"ERROR: {error}")
        if page is not None and not page.is_closed():
            fail_out = shot_dir / f"{slug}__FAILED.png"
            try:
                await page.screenshot(path=str(fail_out), full_page=True)
                shots.append(str(fail_out))
            except Exception:
                pass
    finally:
        if ctx is not None:
            try:
                await ctx.close()
            except Exception:
                pass

    return ExecutionItemResult(
        item_id=plan.source_id,
        source_type=plan.source_type,
        title=plan.title,
        status=status,
        duration_ms=round((time.perf_counter() - t0) * 1000.0, 1),
        screenshots=shots,
        logs=logs,
        error=error,
        used_llm=plan.used_llm,
    )


async def execute_ai_plans_parallel(
    plans: list[TestExecutionPlan],
    run_id: str,
    headed: bool = False,
    slowmo: int = 100,
) -> list[ExecutionItemResult]:
    """Execute multiple AI-planned Playwright scenarios concurrently via asyncio.gather."""
    shot_dir = REPORTS_DIR / "screenshots" / run_id
    shot_dir.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        browser = await _launch_browser(pw, headed=headed, slowmo=slowmo)
        page_lock = asyncio.Lock()
        try:
            results = await asyncio.gather(*[_execute_one_plan(browser, p, shot_dir, page_lock) for p in plans])
        finally:
            await browser.close()
    return list(results)


def run_existing_pytest_suite(
    nodeids: list[str],
    run_id: str,
    headed: bool = False,
    slowmo: int = 100,
    retries: int = 1,
) -> list[ExecutionItemResult]:
    """Execute selected existing pytest-playwright tests (parallelized via pytest-xdist when >1 test)."""
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        *nodeids,
        f"--run-id={run_id}",
        f"--slowmo={slowmo}",
    ]
    if headed:
        cmd.append("--headed")
    if retries > 0:
        cmd.extend(["--reruns", str(retries)])
    if len(nodeids) > 1:
        cmd.extend(["-n", "auto"])

    subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True, check=False)

    runs_dir = REPORTS_DIR / "runs"
    raw_results: list[dict[str, Any]] = []
    if runs_dir.exists():
        for jf in sorted(runs_dir.glob(f"{run_id}*.json")):
            data = json.loads(jf.read_text(encoding="utf-8"))
            raw_results.extend(data.get("results", []))

    by_node: dict[str, dict[str, Any]] = {}
    for entry in raw_results:
        nid = entry["nodeid"]
        prev = by_node.get(nid)
        if prev is None:
            by_node[nid] = {
                **entry,
                "reruns": 1 if entry["outcome"] == "rerun" else 0,
                "final_outcome": entry["outcome"],
            }
        else:
            prev["reruns"] += 1 if entry["outcome"] == "rerun" else 0
            prev["duration_ms"] = round(prev["duration_ms"] + entry["duration_ms"], 1)
            prev["screenshots"] = sorted(set(prev["screenshots"] + entry["screenshots"]))
            prev["final_outcome"] = entry["outcome"]
            if entry.get("error"):
                prev["error"] = entry["error"]

    out: list[ExecutionItemResult] = []
    for row in by_node.values():
        status = "flaky" if (row["reruns"] > 0 and row["final_outcome"] == "passed") else row["final_outcome"]
        out.append(
            ExecutionItemResult(
                item_id=row["name"],
                source_type="existing_pytest",
                title=row["nodeid"],
                status=status,
                duration_ms=row["duration_ms"],
                screenshots=row.get("screenshots", []),
                logs=[f"Markers: {', '.join(row.get('markers', []))}", f"Retries: {row['reruns']}"],
                error=row.get("error", ""),
                used_llm=False,
            )
        )
    return out
