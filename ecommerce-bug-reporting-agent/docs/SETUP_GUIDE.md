# Python Virtual Environment & Phase 1 Setup Guide

This guide explains how to set up and run **ecommerce-bug-reporting-agent** in VS Code or a terminal.

> **Disclaimer:** All datasets and Jira records in this project are **100% synthetic** for educational/portfolio use. Myntra is used solely as a hypothetical e-commerce case study and this project is not affiliated with Myntra.com.

---

## Option A: Using the Shared `Minihelpfulprojects` `.venv` (Recommended if already created)

From `Minihelpfulprojects/ecommerce-bug-reporting-agent`:

```powershell
# Activate the shared virtual environment (PowerShell)
..\.venv\Scripts\Activate.ps1

# Verify Phase 1 packages
python -m pip install -r requirements.txt
```

---

## Option B: Creating a Dedicated Virtual Environment

If you prefer an isolated `.venv` inside `ecommerce-bug-reporting-agent`:

### Windows (PowerShell)
```powershell
cd ecommerce-bug-reporting-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS / Linux
```bash
cd ecommerce-bug-reporting-agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## Selecting the Interpreter in VS Code

1. Open the `ecommerce-bug-reporting-agent` folder (or `Minihelpfulprojects` workspace) in VS Code.
2. Press `Ctrl+Shift+P` → **Python: Select Interpreter**.
3. Choose `..\.venv\Scripts\python.exe` (or `.\.venv\Scripts\python.exe` if you created a local one).

---

## Initial Phase 1 Verification

1. Copy `.env.example` to `.env`:
   ```powershell
   copy .env.example .env
   ```
2. Place your 300-bug CSV in `data/raw/myntra_bugs_300.csv` (or set `BUG_DATASET_PATH` in `.env`).
3. Run environment check & unit tests:
   ```powershell
   python src/main.py --cli
   python -m pytest -v
   ```
4. Preview Jira ingestion without writing to Jira:
   ```powershell
   python -m src.jira.ingest --dry-run --limit 5
   ```
