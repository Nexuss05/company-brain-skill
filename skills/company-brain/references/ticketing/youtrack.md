# YouTrack

## Config

```yaml
provider: youtrack
access: rest
site: https://yourcompany.youtrack.cloud
key_pattern: '[A-Z][A-Z0-9]+-\d+'
rest:
  token_env: YOUTRACK_TOKEN    # permanent token
```

## Mapping

| Contract | YouTrack REST (or its MCP server, if your version has one) |
|---|---|
| `find_issue` | `GET /api/issues?query=project: ACME login&fields=idReadable,summary` |
| `get_issue` | `GET /api/issues/ACME-142?fields=…` |
| `create_issue` | `POST /api/issues` |
| `transition` | `POST /api/commands` with `State In Progress` |
| `comment` | `POST /api/issues/ACME-142/comments` |
| `add_worklog` | **Native**: `POST /api/issues/ACME-142/timeTracking/workItems` with `duration.minutes`, `date` (epoch ms) and `text` |
| `list_assigned` | `GET /api/issues?query=for: me #Unresolved` |

With `access: rest`, `brain.py worklog push` creates the work items itself with the bearer token from `YOUTRACK_TOKEN`. Time tracking must be enabled in the YouTrack project.
