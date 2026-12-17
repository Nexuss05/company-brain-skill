---
code: {{CODE}}
name: "{{NAME}}"
client: {{CLIENT}}
type: {{TYPE}}
phase: {{PHASE}}
health: green
pm: {{PM}}
pm_history:
  - {person: {{PM}}, from: {{TODAY}}}
team: []
stack: []
repos: []
ticketing: {project_key: "", board: "", default_issue: ""}
start: {{TODAY}}
target_date:
milestones: []
summary: "Project created, scope to define."
next_step: "Fill in team, repos and ticketing key, then define the first milestone."
blockers: []
budget_hours:
updated: {{TODAY}}
---
# {{NAME}}

> Where this project is now. The front matter is the truth (scripts, dashboard and AI read it); keep this page in sync. Just tell the AI what happened.

## Now

**Phase:** {{PHASE}} · **Health:** green · **PM:** [[{{PM}}]]
**In short:** project created, scope to define.
**Next step:** fill in team, repos and ticketing key, then define the first milestone.

## Next steps

| What | Who | By |
|---|---|---|
| Define scope and first milestone | [[{{PM}}]] | |

## Milestones

| Milestone | Due | Status |
|---|---|---|

## Risks and blockers

- None

## Key decisions

- (ADRs in `decisions/`)

## Where things are

- Client: [[{{CLIENT}}]]
- Repos:
- Environments (URLs only, never credentials):
- Board / tickets:
- Docs and designs:
- Log: [[LOG]]
