# Pre-Import Validation Report (`MYNTRASYN`)

**Generated:** 2026-12-23  
**Target Jira Project:** `MYNTRASYN` (`Myntra Synthetic Bugs`, ID `10034`, `classic` company-managed)  
**Source Import File:** `data/processed/jira_import.csv`

---

## 1. Pre-Import Checklist Summary

| # | Check | Status | Observed Details |
| :-: | :--- | :---: | :--- |
| 1 | Target Jira Project (`MYNTRASYN`) | **PASS** | Created & verified (`id=10034`, `style=classic`, `Bug` issue type present). |
| 2 | Required Custom Fields (14) | **PASS** | All 14 custom fields created (`customfield_10237` – `customfield_10250`). |
| 3 | CSV Record Count | **PASS** | **300** total rows (`200` Resolved, `100` Unresolved: `Open=40`, `New=40`, `In Progress=20`). |
| 4 | Mandatory Fields Mapped | **PASS** | `Project Key`, `Issue Type`, `Summary`, `Description`, `Priority`, `Status` — 0 missing values. |
| 5 | Workflow Status & Resolution Compatibility | **ACTION NEEDED IN WIZARD** | `MYNTRASYN` Bug workflow uses `To Do`, `In Progress`, `Done`, and site resolutions are `Done`, `Won't Do`, `Duplicate`, `Cannot Reproduce`. Map `Resolved → Done`, `New → To Do`, `Open → To Do`, and `Fixed → Done` in Step 5 of the CSV Import Wizard. |

---

## 2. Created Custom Fields Mapping (`customfield_10237` – `customfield_10250`)

| CSV Column | Jira Custom Field ID |
| :--- | :--- |
| `Affected Area` | `customfield_10237` |
| `Customer Impact` | `customfield_10238` |
| `Frequency` | `customfield_10239` |
| `Reproducibility` | `customfield_10240` |
| `Steps to Reproduce` | `customfield_10241` |
| `Expected Result` | `customfield_10242` |
| `Actual Result` | `customfield_10243` |
| `Root Cause Analysis` | `customfield_10244` |
| `Resolution Details` | `customfield_10245` |
| `Workaround` | `customfield_10246` |
| `RCA Status` | `customfield_10247` |
| `Logs / Evidence` | `customfield_10248` |
| `Business Impact` | `customfield_10249` |
| `Test Data / Preconditions` | `customfield_10250` |

---

## 3. Exact Status & Resolution Mapping for Jira CSV Import Wizard

In Step 5 (**Map field values**) of **Settings → System → External System Import → CSV**:

### Status Mapping
- `Resolved` → **`Done`**
- `In Progress` → **`In Progress`**
- `Open` → **`To Do`**
- `New` → **`To Do`**

### Resolution Mapping
- `Fixed` → **`Done`**
- *(blank on unresolved bugs)* → *(leave blank)*
