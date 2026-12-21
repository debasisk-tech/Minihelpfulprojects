"""Generic dataset store supporting custom JSON overrides via env or UI."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_CUSTOM_PATH = PROJECT_ROOT / "data" / "custom_datasets.json"


def _resolve_custom_path() -> Path:
    raw = os.getenv("CUSTOM_DATASET_PATH", "").strip()
    if raw:
        p = Path(raw)
        return p if p.is_absolute() else (PROJECT_ROOT / p)
    return DEFAULT_CUSTOM_PATH


class DatasetStore:
    """Loads built-in datasets and overlays any user-edited JSON datasets."""

    def _defaults(self) -> dict[str, list[dict[str, Any]]]:
        from datasets.attacks import ATTACKS
        from datasets.conversations import CONVERSATIONS
        from datasets.goldens import GOLDENS
        from datasets.safety import SAFETY_PROMPTS

        return {
            "goldens": [dict(x) for x in GOLDENS],
            "safety": [dict(x) for x in SAFETY_PROMPTS],
            "attacks": [dict(x) for x in ATTACKS],
            "conversations": [dict(x) for x in CONVERSATIONS],
        }

    def load_all(self) -> dict[str, list[dict[str, Any]]]:
        data = self._defaults()
        custom_path = _resolve_custom_path()
        if custom_path.exists():
            try:
                loaded = json.loads(custom_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    for key in ("goldens", "safety", "attacks", "conversations"):
                        if isinstance(loaded.get(key), list):
                            data[key] = loaded[key]
            except Exception:
                pass
        return data

    def get_section(self, section: str) -> list[dict[str, Any]]:
        return self.load_all().get(section, [])

    def save_section(self, section: str, items: list[dict[str, Any]]) -> Path:
        if section not in {"goldens", "safety", "attacks", "conversations"}:
            raise ValueError(f"Unknown dataset section: {section}")
        data = self.load_all()
        data[section] = items
        custom_path = _resolve_custom_path()
        custom_path.parent.mkdir(parents=True, exist_ok=True)
        custom_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return custom_path

    def reset(self) -> None:
        custom_path = _resolve_custom_path()
        if custom_path.exists():
            custom_path.unlink()


dataset_store = DatasetStore()
