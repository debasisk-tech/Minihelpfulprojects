"""Capture all dashboard metric cards to results.json for static showcase."""
from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from metrics_catalog import METRIC_SPECS, evaluate_card


def main() -> None:
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    results = {}
    for spec in METRIC_SPECS:
        print(f"Running {spec.id} ({spec.default_target}, limit={limit})...")
        results[spec.id] = evaluate_card(spec.id, limit=limit).to_dict()

    out_path = Path(__file__).resolve().parent / "results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved {len(results)} card results to {out_path}")


if __name__ == "__main__":
    main()
