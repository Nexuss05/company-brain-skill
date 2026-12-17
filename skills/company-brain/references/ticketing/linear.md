# Linear

## Config

```yaml
provider: linear
access: mcp
site: https://linear.app/yourcompany
key_pattern: '[A-Z][A-Z0-9]+-\d+'     # team key + number, e.g. ENG-142
```

`STATUS.md`: `ticketing: {project_key: ENG, board: "Project name in Linear"}`. Person card: `ticketing_user` = Linear username or email.

## MCP

Connect Linear's official MCP server (`https://mcp.linear.app/mcp`, OAuth). Typical tools (check your session's list):

| Contract | Linear MCP |
|---|---|
| `find_issue` | `list_issues` with a query / team filter |
| `get_issue` | `get_issue` |
| `create_issue` | `create_issue` |
| `transition` | `update_issue` with the target state |
| `comment` | `create_comment` |
| `add_worklog` | **No native time tracking.** Post a comment in the standard worklog format (below) |
| `list_assigned` | `list_issues` filtered by assignee = me, state not completed |

## Worklog format (comments)

```
⏱ worklog · 1h 30m · 2026-12-17 · mario-rossi
OAuth refresh flow, PR #88
```

The same first line on every provider without native time tracking lets anyone (and the dashboard) sum hours later. The brain's own `worklog/` files stay the source for reports.
