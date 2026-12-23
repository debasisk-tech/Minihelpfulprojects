# Dataset Validation Report

- **Dataset:** `data/processed/myntra_bugs_300_cleaned.csv`
- **Overall Status:** **PASS**
- **Total Records:** `300` (`Resolved`: 200, `Unresolved`: 100)
- **Status Breakdown:** {'Resolved': 200, 'Open': 40, 'New': 40, 'In Progress': 20}
- **Priority Breakdown:** {'P3': 115, 'P2': 99, 'P1': 86}

## Validation Checks

| Check | Result | Summary |
| :--- | :---: | :--- |
| 1. Record Counts (300 total / 200 resolved / 100 unresolved) | **PASS** | total=300, resolved=200, unresolved=100 |
| 2. Duplicate Records & Summaries | **PASS** | duplicate_rows=0, duplicate_summaries=0 |
| 3. Mandatory Fields (Summary, Description, Issue Type, Priority, Status) | **PASS** | All mandatory fields populated |
| 4. Allowed Status Values | **PASS** | Statuses={'Resolved': np.int64(200), 'Open': np.int64(40), 'New': np.int64(40), 'In Progress': np.int64(20)} |
| 5. Resolved Bugs Have Resolution, RCA & Resolution Details | **PASS** | All 200 resolved bugs have complete Resolution, RCA, and Resolution Details |
| 6. Unresolved Bugs Have Blank Resolution & RCA Fields | **PASS** | All 100 unresolved bugs have blank Resolution, RCA, and Resolution Details |
| 7. Missing Values Audit (Resolved vs. Unresolved) | **PASS** | Resolved missing columns=0, Unresolved missing columns=5 |
| 8. Date Format Validation (Created, Updated, Resolved) | **PASS** | All dates match valid YYYY-MM-DD format |

## Missing Values Breakdown

| Column | Missing (All) | Missing (Resolved) | Missing (Unresolved) |
| :--- | :---: | :---: | :---: |
| `Resolution` | 100 | 0 | 100 |
| `Fix Version/s` | 100 | 0 | 100 |
| `Resolved` | 100 | 0 | 100 |
| `Root Cause Analysis` | 100 | 0 | 100 |
| `Resolution Details` | 100 | 0 | 100 |

### Details: 7. Missing Values Audit (Resolved vs. Unresolved)

- Resolution: 100 missing (all=100)
- Fix Version/s: 100 missing (all=100)
- Resolved: 100 missing (all=100)
- Root Cause Analysis: 100 missing (all=100)
- Resolution Details: 100 missing (all=100)
