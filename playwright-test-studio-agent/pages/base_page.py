"""Base Page Object with navigation, timing, and step screenshot helpers."""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Callable

from playwright.sync_api import Page


class BasePage:
    """Shared base class for TTACart Page Objects."""

    def __init__(
        self,
        page: Page,
        base_url: str,
        screenshot_fn: Callable[[str], Path | None] | None = None,
    ) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/") + "/"
        self._screenshot_fn = screenshot_fn

    def goto(self, relative_path: str = "") -> float:
        """Navigate to a relative TTACart path and return elapsed milliseconds."""
        t0 = time.perf_counter()
        self.page.goto(f"{self.base_url}{relative_path.lstrip('/')}", wait_until="domcontentloaded")
        return round((time.perf_counter() - t0) * 1000.0, 1)

    def step_screenshot(self, label: str) -> Path | None:
        """Capture a named step screenshot if a screenshot callback is attached."""
        if self._screenshot_fn is None:
            return None
        safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", label).strip("_").lower()
        return self._screenshot_fn(safe or "step")
