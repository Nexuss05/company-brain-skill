# GitLab (gitlab.com or self-managed)

## Config

```yaml
provider: gitlab
access: rest           # rest (brain.py pushes /spend notes), mcp or cli (glab)
site: https://gitlab.com
key_pattern: '#\d+'
rest:
  token_env: GITLAB_TOKEN     # personal access token with api scope
```

`STATUS.md`: `ticketing: {project_key: group/project}`. Keys are `#123` or `group/project#123`.

## Mapping

| Contract | GitLab |
|---|---|
| `find_issue` | MCP search tool, `glab issue list --search`, `GET /projects/:id/issues?search=` |
| `get_issue` | `glab issue view 123`, `GET /projects/:id/issues/:iid` |
| `create_issue` | `glab issue create`, `POST /projects/:id/issues` |
| `transition` | labels / close: `glab issue update`, `PUT /projects/:id/issues/:iid` |
| `comment` | `glab issue note 123 -m "…"`, `POST …/notes` |
| `add_worklog` | **Native time tracking**: a note with the quick action `/spend 1h30m 2026-12-17` |
| `list_assigned` | `glab issue list --assignee=@me`, `GET /issues?assignee_username=` |

With `access: rest`, `brain.py worklog push` posts `POST {site}/api/v4/projects/{url-encoded path}/issues/{iid}/notes` with body `/spend 1h30m YYYY-MM-DD` plus the note, using the token in `GITLAB_TOKEN` (header `PRIVATE-TOKEN`). GitLab then shows the time in the issue's time tracking and in timelogs reports.

GitLab's own MCP server (or community ones) can be used with `access: mcp`; check its tool names in your session.
