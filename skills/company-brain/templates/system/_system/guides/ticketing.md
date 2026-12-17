# Ticketing

The company's ticketing system is in `integrations/ticketing.yaml` (`provider`, `access`, `site`, `key_pattern`). The provider-specific details are in `_system/guides/ticketing/<provider>.md`.

## The contract

Whatever the provider, the brain uses only these operations. Each provider guide maps them to its MCP tools, CLI or API.

| Operation | Input | Output | Used for |
|---|---|---|---|
| `find_issue` | text or query, project key | list of key, title, status, assignee | finding the ticket for a piece of work |
| `get_issue` | key | title, description, status, assignee, estimate, links | context before starting |
| `create_issue` | project key, type, title, description | key | new work agreed with the person |
| `transition` | key, target status | new status | moving work on the board |
| `comment` | key, text | comment id | progress notes, decisions |
| `add_worklog` | key, minutes, date, note, author | worklog id | pushing confirmed hours |
| `list_assigned` | person (ticketing user), status filter | list of keys | workload, "what do I have to do" |

Your own in-house ticketing system works with the brain as soon as its MCP server (or REST API) offers these seven operations: see `ticketing/custom.md`.

## Rules

- Ticket keys in the vault are links, not copies: never mirror the backlog here.
- Read freely. Ask before creating, closing, reassigning or commenting on tickets on someone else's behalf, and before any action visible to the client.
- The ticketing user of each person is `ticketing_user` in their card. Worklogs go only under the person's own account.
- If the provider's tools are not available in this session, say so and print what to do by hand.
