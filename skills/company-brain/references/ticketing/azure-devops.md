# Azure DevOps Boards

## Config

```yaml
provider: azure-devops
access: mcp            # mcp (Azure DevOps MCP server) or cli (az boards)
site: https://dev.azure.com/yourorg
key_pattern: '#\d+'    # work item ids; AB#123 also recognised in branches and commits
```

`STATUS.md`: `ticketing: {project_key: "YourProject", board: "Team board"}`.

## Mapping

| Contract | Azure DevOps |
|---|---|
| `find_issue` | WIQL query (MCP search tool or `az boards query --wiql "…"`) |
| `get_issue` | `az boards work-item show --id 123` |
| `create_issue` | `az boards work-item create --type Task --title "…"` |
| `transition` | update `System.State` |
| `comment` | work item discussion comment (MCP tool or REST `…/comments`) |
| `add_worklog` | **Field-based**: read `Microsoft.VSTS.Scheduling.CompletedWork`, add the hours, write it back (and lower `RemainingWork` if your process uses it). Add a comment in the worklog format for the date and note |
| `list_assigned` | WIQL `[System.AssignedTo] = @Me AND [System.State] <> 'Closed'` |

Example with the CLI (hours are decimal):

```bash
az boards work-item show --id 123 --query "fields.\"Microsoft.VSTS.Scheduling.CompletedWork\""
az boards work-item update --id 123 --fields "Microsoft.VSTS.Scheduling.CompletedWork=6.5"
```

`brain.py worklog push` prints a plan for this provider (no direct REST push): execute it with the MCP server or the CLI, then `brain.py worklog mark-pushed`.
