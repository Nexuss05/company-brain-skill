# Your own ticketing system

The brain talks to any ticketing system that offers the seven operations of the contract. Build one adapter on your side, and nothing in the brain changes.

## Option 1: an MCP server (recommended)

Expose these tools (names exactly like this, so the brain's instructions work without edits):

| Tool | Input (JSON) | Output |
|---|---|---|
| `find_issue` | `{"query": "login", "project_key": "ACME", "limit": 20}` | `[{"key", "title", "status", "assignee", "url"}]` |
| `get_issue` | `{"key": "ACME-142"}` | `{"key", "title", "description", "status", "assignee", "estimate_minutes", "spent_minutes", "links": [], "url"}` |
| `create_issue` | `{"project_key", "type", "title", "description", "assignee"?}` | `{"key", "url"}` |
| `transition` | `{"key", "status"}` | `{"key", "status"}` |
| `comment` | `{"key", "text"}` | `{"id"}` |
| `add_worklog` | `{"key", "minutes", "date": "YYYY-MM-DD", "note", "author"}` | `{"id"}` |
| `list_assigned` | `{"user", "open_only": true}` | `[{"key", "title", "status", "estimate_minutes"}]` |

Authenticate each person with their own account (OAuth or personal token), so every worklog and comment is attributed to them. Then:

```yaml
provider: custom
access: mcp
site: https://tickets.yourcompany.com
key_pattern: '[A-Z][A-Z0-9]+-\d+'
```

## Option 2: a REST endpoint for worklogs

If you only want `brain.py worklog push` to work without an agent, expose:

```
POST {rest.endpoint}
Authorization: Bearer <token from the env variable in rest.token_env>
Content-Type: application/json

{"entries": [{"id": "2026-12-17-mario-rossi-3", "key": "ACME-142", "minutes": 90,
              "date": "2026-12-17", "note": "OAuth refresh flow", "author": "mario-rossi",
              "ticketing_user": "mrossi", "project": "ACME-PORTAL"}]}

200 → {"accepted": ["2026-12-17-mario-rossi-3"], "rejected": [{"id": "…", "reason": "…"}]}
```

```yaml
provider: custom
access: rest
rest:
  endpoint: https://tickets.yourcompany.com/api/brain/worklogs
  token_env: TICKETING_TOKEN
```

`id` is stable: re-sending the same entry must not create a duplicate.

## Migrating from another provider

1. Keep the old provider until the new system has the seven operations.
2. Change `provider`, `access`, `site` and `key_pattern`; update `ticketing.project_key` in each `STATUS.md` and `ticketing_user` in each card.
3. Run `brain.py health`: it lists projects and people still missing the new values.
4. Past worklogs stay in `worklog/`: reports keep working across the switch.
