"""Pytest + Playwright fixtures, headed/slowmo CLI options, step screenshots, and JSON report hook."""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Generator

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pages.cart_page import CartPage
from pages.checkout_page import CheckoutPage
from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage
from src.utils.config import BASE_URL, DEFAULT_TIMEOUT_MS, REPORTS_DIR


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--headed", action="store_true", default=False, help="Run Playwright in headed browser mode.")
    parser.addoption("--slowmo", type=int, default=0, help="Slow down Playwright actions in milliseconds.")
    parser.addoption("--run-id", action="store", default="", help="Run identifier for screenshots and JSON report.")
    parser.addoption(
        "--capture-steps",
        action="store_true",
        default=True,
        help="Capture step screenshots during POM actions.",
    )


def _safe_name(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", name).strip("_")


@pytest.fixture(scope="session")
def run_id(request: pytest.FixtureRequest) -> str:
    rid = str(request.config.getoption("--run-id") or "").strip()
    if rid:
        return rid
    return datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S")


@pytest.fixture(scope="session")
def browser(request: pytest.FixtureRequest) -> Generator[Browser, None, None]:
    headed = bool(request.config.getoption("--headed")) or os.getenv("PLAYWRIGHT_HEADED", "").lower() == "true"
    slowmo = int(request.config.getoption("--slowmo") or 0)
    preferred_channel = os.getenv("PLAYWRIGHT_CHANNEL", "").strip() or None
    with sync_playwright() as p:
        br: Browser | None = None
        last_exc: Exception | None = None
        channels = [preferred_channel] if preferred_channel else ([None, "msedge", "chrome"] if headed else [None, "msedge", "chrome"])
        for ch in channels:
            try:
                kwargs = {"headless": not headed, "slow_mo": slowmo}
                if ch:
                    kwargs["channel"] = ch
                br = p.chromium.launch(**kwargs)
                break
            except Exception as exc:
                last_exc = exc
                if "Application Control" not in str(exc) and "0x11C7" not in str(exc):
                    raise
        if br is None:
            raise last_exc or RuntimeError("Failed to launch Playwright Chromium/Edge/Chrome.")
        yield br
        br.close()


@pytest.fixture()
def page_artifacts(request: pytest.FixtureRequest, run_id: str) -> dict:
    """Per-test artifact store attached to the pytest report node."""
    shot_dir = REPORTS_DIR / "screenshots" / run_id
    shot_dir.mkdir(parents=True, exist_ok=True)
    data = {"screenshots": [], "shot_dir": shot_dir, "test_slug": _safe_name(request.node.name)}
    request.node._studio_artifacts = data
    return data


@pytest.fixture()
def context(browser: Browser) -> Generator[BrowserContext, None, None]:
    ctx = browser.new_context(viewport={"width": 1366, "height": 840})
    ctx.set_default_timeout(DEFAULT_TIMEOUT_MS)
    yield ctx
    ctx.close()


@pytest.fixture()
def page(context: BrowserContext, request: pytest.FixtureRequest) -> Generator[Page, None, None]:
    pg = context.new_page()
    request.node._studio_page = pg
    yield pg
    pg.close()


@pytest.fixture()
def take_step_shot(
    page: Page,
    page_artifacts: dict,
    request: pytest.FixtureRequest,
) -> Callable[[str], Path | None]:
    capture = bool(request.config.getoption("--capture-steps"))

    def _shoot(label: str) -> Path | None:
        if not capture or page.is_closed():
            return None
        idx = len(page_artifacts["screenshots"]) + 1
        fname = f"{page_artifacts['test_slug']}__step{idx:02d}_{_safe_name(label)}.png"
        out = page_artifacts["shot_dir"] / fname
        try:
            page.screenshot(path=str(out), full_page=False)
            page_artifacts["screenshots"].append(str(out))
            return out
        except Exception:
            return None

    return _shoot


@pytest.fixture()
def login_page(page: Page, take_step_shot: Callable[[str], Path | None]) -> LoginPage:
    return LoginPage(page, BASE_URL, screenshot_fn=take_step_shot)


@pytest.fixture()
def inventory_page(page: Page, take_step_shot: Callable[[str], Path | None]) -> InventoryPage:
    return InventoryPage(page, BASE_URL, screenshot_fn=take_step_shot)


@pytest.fixture()
def cart_page(page: Page, take_step_shot: Callable[[str], Path | None]) -> CartPage:
    return CartPage(page, BASE_URL, screenshot_fn=take_step_shot)


@pytest.fixture()
def checkout_page(page: Page, take_step_shot: Callable[[str], Path | None]) -> CheckoutPage:
    return CheckoutPage(page, BASE_URL, screenshot_fn=take_step_shot)


@pytest.fixture()
def std_inventory(login_page: LoginPage, inventory_page: InventoryPage) -> InventoryPage:
    """Log in as standard_user and return InventoryPage."""
    login_page.open()
    login_page.login("standard_user")
    return inventory_page


def pytest_configure(config: pytest.Config) -> None:
    config._studio_results = []


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "teardown":
        return
    if rep.when == "setup" and not rep.failed:
        return

    artifacts = getattr(item, "_studio_artifacts", {"screenshots": []})
    pg: Page | None = getattr(item, "_studio_page", None)
    if rep.failed and pg is not None and not pg.is_closed():
        shot_dir = artifacts.get("shot_dir")
        if shot_dir:
            fail_path = Path(shot_dir) / f"{artifacts['test_slug']}__FAILED.png"
            try:
                pg.screenshot(path=str(fail_path), full_page=True)
                artifacts["screenshots"].append(str(fail_path))
            except Exception:
                pass

    status = "passed" if rep.passed else ("rerun" if getattr(rep, "rerun", 0) else "failed")
    # pytest-rerunfailures marks intermediate failures with rep.outcome == 'rerun'
    if rep.outcome == "rerun":
        status = "rerun"

    item.config._studio_results.append(
        {
            "nodeid": item.nodeid,
            "name": item.name,
            "outcome": status,
            "duration_ms": round(rep.duration * 1000.0, 1),
            "markers": [m.name for m in item.iter_markers()],
            "screenshots": list(artifacts.get("screenshots", [])),
            "error": str(rep.longrepr) if rep.failed else "",
        }
    )


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    results = getattr(session.config, "_studio_results", [])
    if not results:
        return
    rid = str(session.config.getoption("--run-id") or "").strip() or "latest"
    runs_dir = REPORTS_DIR / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    out = runs_dir / f"{rid}.json"
    out.write_text(
        json.dumps(
            {
                "run_id": rid,
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "exitstatus": exitstatus,
                "results": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
