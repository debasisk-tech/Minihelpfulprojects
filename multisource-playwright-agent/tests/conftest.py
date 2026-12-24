"""Lightweight Playwright + Pytest fixtures with headed/headless support, Windows Edge/Chrome fallback, and JSON/screenshot reporting."""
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

from pages.ttacart_pages import CartCheckoutPage, InventoryPage, LoginPage

BASE_URL = os.getenv("TTACART_BASE_URL", "https://app.thetestingacademy.com/playwright/ttacart/").rstrip("/") + "/"
REPORTS_DIR = PROJECT_ROOT / "reports"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--headed", action="store_true", default=False, help="Run Playwright in headed mode.")
    parser.addoption("--slowmo", type=int, default=0, help="SlowMo delay in ms.")
    parser.addoption("--run-id", action="store", default="", help="Run ID for screenshots and JSON report.")


def _slug(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", text).strip("_")


@pytest.fixture(scope="session")
def run_id(request: pytest.FixtureRequest) -> str:
    rid = str(request.config.getoption("--run-id") or "").strip()
    return rid or datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S")


@pytest.fixture(scope="session")
def browser(request: pytest.FixtureRequest) -> Generator[Browser, None, None]:
    headed = bool(request.config.getoption("--headed")) or os.getenv("PLAYWRIGHT_HEADED", "").lower() == "true"
    slowmo = int(request.config.getoption("--slowmo") or 0)
    preferred = os.getenv("PLAYWRIGHT_CHANNEL", "").strip() or None
    channels = [preferred] if preferred else [None, "msedge", "chrome"]

    with sync_playwright() as p:
        br: Browser | None = None
        last_exc: Exception | None = None
        for ch in channels:
            br = None
            try:
                kw = {"headless": not headed, "slow_mo": slowmo}
                if ch:
                    kw["channel"] = ch
                br = p.chromium.launch(**kw)
                probe_ctx = br.new_context()
                probe_ctx.new_page()
                probe_ctx.close()
                break
            except Exception as exc:
                last_exc = exc
                if br is not None:
                    try:
                        br.close()
                    except Exception:
                        pass
                br = None
                msg = str(exc)
                if "Application Control" not in msg and "0x11C7" not in msg and "Target crashed" not in msg:
                    raise
        if br is None:
            raise last_exc or RuntimeError("Could not launch Playwright browser.")
        yield br
        br.close()


@pytest.fixture()
def page_artifacts(request: pytest.FixtureRequest, run_id: str) -> dict:
    shot_dir = REPORTS_DIR / "screenshots" / run_id
    shot_dir.mkdir(parents=True, exist_ok=True)
    data = {"screenshots": [], "shot_dir": shot_dir, "slug": _slug(request.node.name)}
    request.node._artifacts = data
    return data


@pytest.fixture()
def context(browser: Browser) -> Generator[BrowserContext, None, None]:
    ctx = browser.new_context(viewport={"width": 1366, "height": 840})
    ctx.set_default_timeout(10000)
    yield ctx
    ctx.close()


@pytest.fixture()
def page(context: BrowserContext, request: pytest.FixtureRequest) -> Generator[Page, None, None]:
    pg = context.new_page()
    request.node._pw_page = pg
    yield pg
    pg.close()


@pytest.fixture()
def take_shot(page: Page, page_artifacts: dict) -> Callable[[str], Path | None]:
    def _shoot(label: str) -> Path | None:
        if page.is_closed():
            return None
        idx = len(page_artifacts["screenshots"]) + 1
        out = page_artifacts["shot_dir"] / f"{page_artifacts['slug']}__step{idx:02d}_{_slug(label)}.png"
        try:
            page.screenshot(path=str(out))
            page_artifacts["screenshots"].append(str(out))
            return out
        except Exception:
            return None

    return _shoot


@pytest.fixture()
def login_page(page: Page, take_shot: Callable[[str], Path | None]) -> LoginPage:
    return LoginPage(page, BASE_URL, screenshot_fn=take_shot)


@pytest.fixture()
def inventory_page(page: Page, take_shot: Callable[[str], Path | None]) -> InventoryPage:
    return InventoryPage(page, BASE_URL, screenshot_fn=take_shot)


@pytest.fixture()
def cart_checkout_page(page: Page, take_shot: Callable[[str], Path | None]) -> CartCheckoutPage:
    return CartCheckoutPage(page, BASE_URL, screenshot_fn=take_shot)


@pytest.fixture()
def std_inventory(login_page: LoginPage, inventory_page: InventoryPage) -> InventoryPage:
    login_page.open()
    login_page.login("standard_user")
    return inventory_page


def pytest_configure(config: pytest.Config) -> None:
    config._run_results = []


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "teardown" or (rep.when == "setup" and not rep.failed):
        return

    artifacts = getattr(item, "_artifacts", {"screenshots": []})
    pg: Page | None = getattr(item, "_pw_page", None)
    if rep.failed and pg is not None and not pg.is_closed() and artifacts.get("shot_dir"):
        fail_path = Path(artifacts["shot_dir"]) / f"{artifacts['slug']}__FAILED.png"
        try:
            pg.screenshot(path=str(fail_path), full_page=True)
            artifacts["screenshots"].append(str(fail_path))
        except Exception:
            pass

    status = "rerun" if rep.outcome == "rerun" else ("passed" if rep.passed else "failed")
    item.config._run_results.append(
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
    results = getattr(session.config, "_run_results", [])
    if not results:
        return
    rid = str(session.config.getoption("--run-id") or "").strip() or "latest"
    runs_dir = REPORTS_DIR / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    worker_id = os.getenv("PYTEST_XDIST_WORKER", f"pid{os.getpid()}")
    (runs_dir / f"{rid}__{worker_id}.json").write_text(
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
