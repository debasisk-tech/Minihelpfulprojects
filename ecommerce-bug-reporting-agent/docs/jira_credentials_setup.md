# Jira Cloud Credentials & Connectivity Guide

## 1. Generate a Jira Cloud API Token
1. Sign in to [https://id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens).
2. Click **Create API token**, give it a label (e.g., `myntra-bug-agent`), and copy the token.

## 2. Configure `.env` (Never Commit `.env`)
Copy `.env.example` to `.env` inside `ecommerce-bug-reporting-agent/` and set:

```ini
JIRA_BASE_URL=https://your-domain.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your_copied_api_token
JIRA_PROJECT_KEY=MYNTRASYN
```

## 3. Test Connectivity & Inspect Project Configuration (Read-Only)
Run the read-only inspection CLI (makes only `GET` requests—never creates, updates, or deletes tickets):

```powershell
cd ecommerce-bug-reporting-agent
..\.venv\Scripts\python.exe -m src.jira.inspect_jira --verbose
```

This prints:
- Authenticated Jira user (`displayName`, `accountId`, `active`)
- Project details (`id`, `key`, `name`, `style`)
- Available issue types & priorities
- Available workflow statuses grouped by issue type
- Project components
- Site custom fields (`id`, `name`, `schema_type`) so you can copy any custom field IDs into `.env` (`JIRA_CF_*`).
