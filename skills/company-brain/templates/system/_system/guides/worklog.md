# Worklog: hours, automatically and with consent

## How hours are collected

- At the end of every AI turn and session, the hook reads the agent's own session log on this machine (Claude Code; Codex with `brain.py worklog collect`). It keeps only: timestamps, working folder, Git branch, ticket keys and the paths of files touched. **It never stores the text of prompts or answers.**
- The project comes from the folder (the `repos` of each project, or the `repos` map in `~/.company-brain/config.json`); the ticket from the branch name (`feature/ACME-142-login`) or from a ticket key the person wrote.
- Time between two events counts as work; a pause longer than `worklog.idle_minutes` does not.
- Raw sessions stay on the machine, in `~/.company-brain/sessions/`. Nothing is shared until the person confirms.

## The daily loop

1. **Draft.** `brain.py worklog draft [--date YYYY-MM-DD]` groups the day by project and ticket, rounded up to `rounding_minutes`. The session-start context reminds the person when a past day has an unconfirmed draft.
2. **Complete.** Work outside AI sessions (meetings, calls, reviews, coding without the assistant): `brain.py worklog add --project CODE [--ticket KEY] --minutes 60 --note "Sprint planning"`. Corrections: `brain.py worklog draft --set <n> --minutes 45` or `--drop <n>`.
3. **Confirm.** `brain.py worklog confirm [--date …]` writes the confirmed entries to `worklog/<YYYY-MM>/<person>.jsonl` in the vault (one file per person: no conflicts).
4. **Push.** `brain.py worklog push [--date …]`:
   - `access: rest` (Jira, custom): the script sends the worklogs itself, with the token from the environment variable named in `integrations/ticketing.yaml`. `--dry-run` shows the requests first.
   - `access: mcp` or `cli`: the script prints a plan (one line per entry: ticket, minutes, date, note). Execute it with the provider's tool for "add worklog" (`_system/guides/ticketing/<provider>.md`), then `brain.py worklog mark-pushed --date … --ids …`.
   - Entries without a ticket go to `ticketing.default_issue` of the project, or `worklog.internal_issue`, or stay internal (reported, not pushed).

## Rules

- Only the person's own hours, only after their confirmation (unless the company set `worklog.push: auto`).
- Notes describe the work ("OAuth refresh flow, PR #88"), never personal matters.
- `brain.py report --month YYYY-MM [--project CODE] [--person ID]` sums confirmed hours. Projects with `budget_hours` show the percentage used.

## Legal note for the company

Automatic time collection can count as a tool for monitoring employees. In the EU it needs a GDPR notice to employees; in some countries (for example Italy, art. 4 of the Workers' Statute) also a union agreement or an authorisation. The defaults are designed to minimise data (only brain-related sessions, no conversation text, employee confirmation), but the company must check its own obligations before turning it on. It can be turned off with `worklog.enabled: false`.
