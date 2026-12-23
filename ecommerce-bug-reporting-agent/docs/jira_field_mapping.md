# Jira Field Mapping Guide

This document describes how the 32 columns in `data/processed/jira_import.csv` map to **Standard Jira Cloud Fields** and **Jira Custom Fields**.

---

## 1. Standard Jira Fields (17 Columns)

| CSV Column | Jira Target Field | Transformation / Notes |
| :--- | :--- | :--- |
| `Project Key` | **Project key** | Set to `MYNTRASYN` (from `.env` `JIRA_PROJECT_KEY`). |
| `Issue Type` | **Issue Type** | `Bug` (all 300 rows). |
| `Summary` | **Summary** | Preserved from original CSV. |
| `Description` | **Description** | Preserved from original CSV. |
| `Priority` | **Priority** | Normalized: `P1` → `High`, `P2` → `Medium`, `P3` → `Low`. |
| `Status` | **Status** | `Resolved` (200), `Open` (40), `New` (40), `In Progress` (20). *Requires matching workflow statuses.* |
| `Resolution` | **Resolution** | `Fixed` for resolved bugs; blank for unresolved bugs. |
| `Component/s` | **Component/s** | Maps to Jira Project Components (e.g., `Authentication`, `Checkout`). |
| `Labels` | **Labels** | Converted from comma-separated to space-separated (`ecommerce login synthetic-data`). |
| `Environment` | **Environment** | Browser / OS / App version (e.g., `Chrome 131 / Android 15`). |
| `Affects Version/s` | **Affects Version/s** | `Demo Storefront 1.0`. |
| `Fix Version/s` | **Fix Version/s** | `Demo Storefront 1.1` (for resolved bugs; blank for unresolved). |
| `Reporter` | **Reporter** | Synthetic username (`customer.support`, etc.) — map or default to importer in Jira wizard. |
| `Assignee` | **Assignee** | Synthetic team (`checkout.team`, etc.) — map or leave unassigned if no matching Atlassian account. |
| `Created` | **Date Created** | `YYYY-MM-DD` (use `yyyy-MM-dd` in Jira CSV import date format). |
| `Updated` | **Date Modified** | `YYYY-MM-DD`. |
| `Resolved` | **Date Resolved** | `YYYY-MM-DD` for resolved bugs; blank for unresolved bugs. |

---

## 2. Custom Fields Required in Jira Cloud (14 + 1 Source Columns)

Create these custom fields in **Jira Settings → Issues → Custom fields** (and add them to your `MYNTRASYN` Bug Create/Edit/View screens) before mapping them in the CSV Importer:

| # | CSV Column | Recommended Jira Custom Field Type | Populated On |
| :-: | :--- | :--- | :--- |
| 1 | `Affected Area` | Text Field (single line) or Select List | All 300 rows |
| 2 | `Customer Impact` | Select List (single choice): `Low`, `Medium`, `High`, `Critical` | All 300 rows |
| 3 | `Frequency` | Select List (single choice) or Text Field (single line) | All 300 rows |
| 4 | `Reproducibility` | Select List (single choice) or Text Field (single line) | All 300 rows |
| 5 | `Steps to Reproduce` | Paragraph (supports rich text / multi-line) | All 300 rows |
| 6 | `Expected Result` | Paragraph (multi-line) | All 300 rows |
| 7 | `Actual Result` | Paragraph (multi-line) | All 300 rows |
| 8 | `Root Cause Analysis` | Paragraph (multi-line) | 200 Resolved rows only |
| 9 | `Resolution Details` | Paragraph (multi-line) | 200 Resolved rows only |
| 10 | `Workaround` | Paragraph (multi-line) | All 300 rows |
| 11 | `RCA Status` | Select List (single choice): `Completed`, `Pending`, `In Progress` | All 300 rows |
| 12 | `Logs / Evidence` | Text Field (single line) or Paragraph | All 300 rows |
| 13 | `Business Impact` | Paragraph (multi-line) | All 300 rows |
| 14 | `Test Data / Preconditions` | Paragraph (multi-line) | All 300 rows |
| 15 | *(Optional)* `Source` | Text Field (single line) | All 300 rows |
