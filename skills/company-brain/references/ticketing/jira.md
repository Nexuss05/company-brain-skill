# Jira (Atlassian Cloud or Data Center)

## Config (`integrations/ticketing.yaml`)

```yaml
provider: jira
access: mcp            # mcp (Atlassian Rovo MCP server) or rest (brain.py pushes worklogs itself)
site: https://yourcompany.atlassian.net
key_pattern: '[A-Z][A-Z0-9]+-\d+'
rest:
  api_version: 3       # 3 = Cloud, 2 = Data Center / Server
  token_env: TICKETING_TOKEN   # Cloud: API token · Data Center: personal access token
  user_env: TICKETING_USER     # Cloud only: the account email
```

In each project's `STATUS.md`: `ticketing: {project_key: ACME, board: "ACME board", default_issue: ACME-1}`. In each person's card: `ticketing_user` = Atlassian account id (find it with `lookupJiraAccountId`).

## MCP (recommended)

Connect the official Atlassian Rovo MCP server (`https://mcp.atlassian.com/v2/mcp`, OAuth: each person signs in with their own account, so every action is theirs). Many tools need the `cloudId`: get it once with `getAccessibleAtlassianResources`.

| Contract | Atlassian MCP tool |
|---|---|
| `find_issue` | `searchJiraIssuesUsingJql` (e.g. `project = ACME AND text ~ "login" ORDER BY updated DESC`) |
| `get_issue` | `getJiraIssue` |
| `create_issue` | `createJiraIssue` (types: `getJiraProjectIssueTypesMetadata`) |
| `transition` | `getTransitionsForJiraIssue` → `transitionJiraIssue` |
| `comment` | `addCommentToJiraIssue` |
| `add_worklog` | `addWorklogToJiraIssue` (time spent like `1h 30m`, started date) |
| `list_assigned` | `searchJiraIssuesUsingJql` with `assignee = "<accountId>" AND statusCategory != Done` |

Tool names can change with server versions: check the list your session shows.

## REST (`access: rest`)

`brain.py worklog push` calls `POST {site}/rest/api/{3|2}/issue/{KEY}/worklog` with `timeSpentSeconds`, `started` and the note (Cloud: Atlassian Document Format; Data Center: plain text). Cloud uses basic auth (email + API token), Data Center a bearer personal access token. Tokens only from environment variables, never in the vault. Try `--dry-run` first.

## Notes

- Jira rejects worklogs on issues the user cannot edit and, by default, worklogs shorter than one minute.
- Time tracking must be enabled in the Jira project; otherwise worklogs fail with a field error.
