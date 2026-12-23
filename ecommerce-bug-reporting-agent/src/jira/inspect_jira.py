"""Read-only CLI to verify Jira connectivity and inspect project configuration."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.jira.client import JiraClient, JiraClientError


def main() -> None:
    parser = argparse.ArgumentParser(description="Test Jira Cloud connectivity and inspect project metadata (read-only).")
    parser.add_argument("--project-key", type=str, default=None, help="Optional Jira project key override.")
    parser.add_argument("--verbose", action="store_true", help="Enable INFO logging (no credentials logged).")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    client = JiraClient()
    try:
        summary = client.inspect_project_configuration(project_key=args.project_key)
        print(json.dumps(summary, indent=2))
    except JiraClientError as exc:
        print(f"Jira inspection failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
