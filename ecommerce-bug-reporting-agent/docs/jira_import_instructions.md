# Jira Cloud CSV Import Instructions

This guide explains how to import `data/processed/jira_import.csv` (all **300** Myntra synthetic bugs) into your `MYNTRASYN` Jira Cloud project using Jira's **External System Import** wizard.

---

## Prerequisites

1. **Create the Jira Project:** Ensure project key `MYNTRASYN` exists in Jira Cloud (recommended: **Company-managed** Software/Bug project so all custom fields and workflow statuses are configurable).
2. **Create Custom Fields (if mapping all 14 custom columns):**
   - Go to **Settings (gear icon) → Issues → Custom fields → Create custom field**.
   - Create the 14 custom fields listed in [docs/jira_field_mapping.md](jira_field_mapping.md) and associate them with your `MYNTRASYN` **Create**, **Edit**, and **View** issue screens.
3. **Configure Workflow Statuses:**
   - Ensure the `MYNTRASYN` Bug workflow includes all 4 statuses present in the CSV:
     - `New`
     - `Open`
     - `In Progress`
     - `Resolved` *(with `Fixed` available as a Resolution)*

---

## Step-by-Step: Mapping Fields in Jira's CSV Import UI

1. Go to **Settings (gear icon) → System → External System Import** (under *Import and Export*) → choose **CSV**.
   > **Tip:** Only **Jira Site Administrators** using **System → External System Import** can map `Status`, `Resolution`, `Created`, `Updated`, and `Resolved`. The project-level *Import Issues from CSV* (non-admin) screen restricts several system fields.
2. **Upload CSV:**
   - Select `data/processed/jira_import.csv`.
   - File encoding: `UTF-8`.
   - Delimiter: `,`.
3. **Project & Date Format:**
   - Select **Defined in CSV** (or select `MYNTRASYN`).
   - Set **Date format** to: `yyyy-MM-dd`.
4. **Map Fields:**
   - Map each **Standard Jira Field** (`Summary`, `Description`, `Issue Type`, `Priority`, `Status`, `Resolution`, `Component/s`, `Labels`, `Environment`, `Affects Version/s`, `Fix Version/s`, `Created`, `Updated`, `Resolved`) to its matching Jira field.
   - For **`Reporter`** and **`Assignee`**: if `customer.support` / `checkout.team` do not exist as Atlassian accounts in your site, either leave them unmapped (Jira defaults Reporter to you and Assignee to Unassigned) or map them to your test user.
   - Map the **14 Custom Fields** (`Affected Area`, `Customer Impact`, `Frequency`, `Reproducibility`, `Steps to Reproduce`, `Expected Result`, `Actual Result`, `Root Cause Analysis`, `Resolution Details`, `Workaround`, `RCA Status`, `Logs / Evidence`, `Business Impact`, `Test Data / Preconditions`) to the custom fields you created.
5. **Map Field Values:**
   - Check **"Map field value"** for `Status`, `Priority`, and `Resolution` so you can verify `Resolved → Resolved`, `Fixed → Fixed`, and `High/Medium/Low` match your Jira configuration.
6. **Validate & Begin Import:**
   - Click **Validate** first to catch any missing statuses, components, or unmapped values before clicking **Begin Import**.

---

## Jira Cloud Workflow Limitations for `Status` & `Resolution`

1. **Admin External System Import vs. Project CSV Import:**
   - In Jira Cloud, **non-admin** project-level CSV import often ignores or blocks `Status`, `Resolution`, and historical `Created`/`Resolved` dates. Always use **Jira Settings → System → External System Import → CSV** as a Site Admin.
2. **Workflow Statuses Must Pre-Exist:**
   - The CSV importer does **not** automatically create missing workflow statuses. If `New`, `Open`, or `Resolved` is missing from your `MYNTRASYN` workflow (for example, default Jira workflows often use `To Do` / `In Progress` / `Done`), either add `New`, `Open`, and `Resolved` to the workflow or map them in Step 5 (**Map field value**: e.g. `New → To Do`, `Resolved → Done`).
3. **Resolution Field Behavior:**
   - Setting `Resolution` to `Fixed` on an unresolved status (`Open`, `New`, `In Progress`) would mark the issue as resolved in Jira reports; `jira_import.csv` keeps `Resolution` **blank** for all 100 unresolved bugs and **`Fixed`** only for the 200 `Resolved` bugs.
   - If your `Resolved`/`Done` transition screen requires a Resolution, ensure `Fixed` exists under **Settings → Issues → Resolutions**.
4. **Team-Managed vs. Company-Managed Projects:**
   - Team-managed projects have stricter per-project field scoping in the global CSV importer. A **Company-managed** project gives you full control over custom fields, screens, components, and status/resolution mapping during import.
