"""Batch ingest 30 TTACart demo items (10 Bugs, 10 Tasks, 10 Stories) into Jira Cloud REST v3."""
from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)

DEFAULT_CSV = PROJECT_ROOT / "data" / "jira_seed_30.csv"


def _adf_text(text: str) -> dict[str, Any]:
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": text or "No description."}]}
        ],
    }


def _jira_session() -> tuple[requests.Session, str, str]:
    base_url = os.getenv("JIRA_BASE_URL", "").strip().rstrip("/")
    email = os.getenv("JIRA_EMAIL", "").strip()
    token = os.getenv("JIRA_API_TOKEN", "").strip()
    project_key = os.getenv("JIRA_PROJECT_KEY", "").strip()
    if not all([base_url, email, token, project_key]) or "your-" in base_url or "your_" in token:
        raise ValueError("Missing or placeholder Jira credentials in .env (JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN, JIRA_PROJECT_KEY).")

    sess = requests.Session()
    sess.auth = (email, token)
    sess.headers.update({"Accept": "application/json", "Content-Type": "application/json"})
    return sess, base_url, project_key


def _existing_summaries(sess: requests.Session, base_url: str, project_key: str) -> set[str]:
    summaries: set[str] = set()
    next_token: str | None = None
    while True:
        params: dict[str, Any] = {
            "jql": f"project = {project_key}",
            "fields": "summary",
            "maxResults": 100,
        }
        if next_token:
            params["nextPageToken"] = next_token
        resp = sess.get(f"{base_url}/rest/api/3/search/jql", params=params, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        for issue in data.get("issues", []):
            s = (issue.get("fields", {}).get("summary") or "").strip()
            if s:
                summaries.add(s)
        next_token = data.get("nextPageToken")
        if not next_token or data.get("isLast", True):
            break
    return summaries


def _ensure_project_exists(sess: requests.Session, base_url: str, project_key: str) -> None:
    """Verify target Jira project exists, or create a fresh Scrum project for it."""
    proj_resp = sess.get(f"{base_url}/rest/api/3/project/{project_key}", timeout=15)
    if proj_resp.status_code == 200:
        return
    if proj_resp.status_code != 404:
        proj_resp.raise_for_status()

    me = sess.get(f"{base_url}/rest/api/3/myself", timeout=15)
    me.raise_for_status()
    lead_id = me.json()["accountId"]

    create_payload = {
        "key": project_key,
        "name": f"TTACart Demo ({project_key})",
        "projectTypeKey": "software",
        "projectTemplateKey": "com.pyxis.greenhopper.jira:gh-simplified-agility-scrum",
        "description": "Synthetic TTACart demo Bugs, Tasks, and Stories for multisource-playwright-agent.",
        "leadAccountId": lead_id,
    }
    cr = sess.post(f"{base_url}/rest/api/3/project", json=create_payload, timeout=20)
    if not cr.ok:
        raise RuntimeError(f"Could not create Jira project {project_key}: {cr.status_code} {cr.text}")
    print(f"Created Jira project: {project_key}")


def ingest_seed_csv(csv_path: Path = DEFAULT_CSV, dry_run: bool = False) -> dict[str, int]:
    """Read jira_seed_30.csv and create Bug/Task/Story tickets in Jira (idempotent)."""
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))

    if dry_run:
        counts: dict[str, int] = {}
        for r in rows:
            t = r["Issue Type"].strip()
            counts[t] = counts.get(t, 0) + 1
        print(f"[DRY RUN] Parsed {len(rows)} rows from {csv_path.name}: {counts}")
        return {"total": len(rows), "created": 0, "skipped": 0}

    sess, base_url, project_key = _jira_session()
    _ensure_project_exists(sess, base_url, project_key)

    existing = _existing_summaries(sess, base_url, project_key)
    created = 0
    skipped = 0

    for row in rows:
        summary = row["Summary"].strip()
        if summary in existing:
            skipped += 1
            continue

        issue_type = row["Issue Type"].strip()
        labels = [lbl.strip() for lbl in row.get("Labels", "").split(",") if lbl.strip()]
        payload = {
            "fields": {
                "project": {"key": project_key},
                "issuetype": {"name": issue_type},
                "summary": summary,
                "description": _adf_text(row.get("Description", "")),
                "priority": {"name": row.get("Priority", "Medium").strip()},
                "labels": labels,
            }
        }
        r = sess.post(f"{base_url}/rest/api/3/issue", json=payload, timeout=20)
        if not r.ok:
            raise RuntimeError(f"Failed creating {issue_type} '{summary}': {r.status_code} {r.text}")
        created += 1
        print(f"Created [{issue_type}] {r.json().get('key')}: {summary}")

    return {"total": len(rows), "created": created, "skipped": skipped}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest 30 TTACart demo Jira items (10 Bugs, 10 Tasks, 10 Stories).")
    parser.add_argument("--dry-run", action="store_true", help="Validate CSV without calling Jira.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    args = parser.parse_args(argv)
    stats = ingest_seed_csv(csv_path=args.csv, dry_run=args.dry_run)
    print(f"Done: {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
