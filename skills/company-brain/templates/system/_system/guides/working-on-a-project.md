# Working on a project

## The three files of a project

| File | What it is | Rule |
|---|---|---|
| `STATUS.md` | Where we are now. The front matter is read by the scripts, the dashboard and every AI session; the body is for people | Always current. If body and front matter disagree, the front matter wins: fix the body |
| `LOG.md` | What happened, newest first, one line per event | Append only, through `brain.py log` |
| `decisions/ADR-NNNN-<slug>.md` | Why we chose what we chose | One file per decision, never rewritten: a new decision supersedes the old one |

`docs/` holds anything else worth keeping (architecture notes, runbooks, client documents). Large binaries stay in the repo or the document store: link them.

## STATUS.md front matter

| Key | Meaning |
|---|---|
| `code` | UPPERCASE id, also the folder name |
| `name`, `client`, `type` | Display name, client id (`clients/<id>.md`, or `internal`), project type (a file in `playbooks/`) |
| `phase` | One of `company/phases.yaml` (or `on-hold`) |
| `health` | `green` on track · `yellow` at risk · `red` off track. Say why in `summary` when not green |
| `pm`, `pm_history` | Current PM and every PM with dates. Changed only through `brain.py handover` |
| `team` | `- {person: id, role: backend, pct: 50, from: date, until: date}`: who works on it and how much of their week. This is the only place where allocation lives |
| `stack` | Main technologies (used to match lessons and people) |
| `repos` | Git remotes or repo names: the hooks use them to recognise the project from a working folder |
| `ticketing` | `project_key` (Jira/Linear/YouTrack key, GitHub/GitLab `org/repo`), `board`, `default_issue` for work without a ticket |
| `start`, `target_date`, `milestones` | Dates. `milestones: - {name, due, status: open|done|late}` |
| `summary`, `next_step`, `blockers` | One line each (blockers: a list). `next_step` is a single plain action |
| `budget_hours` | Sold or planned hours, if any (the report compares it with confirmed hours) |
| `updated` | Date of the last change. `brain.py health` warns after `stale_status_days` |

## Creating a project

1. Check `projects/_portfolio.md` and `clients/` for the same project or client under a slightly different name. Ask before creating a duplicate.
2. `brain.py new-project "Name" --client <id> --type <type> --pm <id> [--code CODE]`. The code defaults to the client and project name (`ACME-PORTAL`). If the client is new, create it first with `brain.py new-client`.
3. Fill in `repos`, `ticketing.project_key`, `team`, `stack`, `target_date`, the first milestones and `next_step`. Ask for what you don't know; leave `TBD`.
4. `brain.py digest`.

A project already running when the vault is created does not restart from discovery: ask where it is, set the real phase, and import what exists (decisions, docs). Phases with no material get the note "not documented in the vault" in the log.

## Answering "where are we?"

From `STATUS.md`, in a few lines: phase and health, last thing that happened (head of `LOG.md`), next steps with owner and date, blockers or what we wait for from the client. Compare dates with today and put overdue items first. If the person tells you their role, start from what concerns them.

## Log lines

`- YYYY-MM-DD · person-id · TICKET · what happened` (`—` when there is no ticket). One event per line, written so that someone who was not there understands it in six months. `brain.py log` writes the line in the right place and the right form.
