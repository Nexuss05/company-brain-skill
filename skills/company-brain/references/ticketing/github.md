# GitHub Issues and Projects

## Config

```yaml
provider: github
access: mcp            # mcp (GitHub MCP server), cli (gh) or rest
site: https://github.com
key_pattern: '#\d+'
rest:
  token_env: GITHUB_TOKEN
```

`STATUS.md`: `ticketing: {project_key: your-org/your-repo, board: "Project board name"}`. Ticket keys are `#123` (the repo comes from the project) or `org/repo#123`. Branches like `123-fix-login` or `feature/123-login` are recognised.

## Mapping

| Contract | GitHub MCP server | gh CLI |
|---|---|---|
| `find_issue` | `search_issues` | `gh issue list --search "…"` |
| `get_issue` | `get_issue` | `gh issue view 123` |
| `create_issue` | `create_issue` | `gh issue create` |
| `transition` | `update_issue` (state, labels) or the Projects status field | `gh issue close/reopen`, `gh project item-edit` |
| `comment` | `add_issue_comment` | `gh issue comment 123` |
| `add_worklog` | **No native time tracking**: comment in the worklog format; optionally a number field "Hours" in Projects | `gh issue comment 123 --body "…"` |
| `list_assigned` | `list_issues` with `assignee` | `gh issue list --assignee @me` |

With `access: rest`, `brain.py worklog push` posts the worklog comment itself (`POST /repos/{org}/{repo}/issues/{n}/comments`) with the token from `GITHUB_TOKEN`.

Worklog comment format:

```
⏱ worklog · 1h 30m · 2026-12-17 · mario-rossi
OAuth refresh flow
```
