# Worklog: hours from AI sessions, confirmed by the person, pushed to ticketing

The idea: nobody fills timesheets from memory. The agent sessions already know when someone worked, in which repository, on which branch. The brain turns that into a daily draft; the person corrects and confirms it in one minute; confirmed hours go to the vault and to the ticketing system.

## Where hours come from

1. **AI sessions** (automatic). Claude Code transcripts (`~/.claude/projects/*/*.jsonl`) and Codex sessions (`~/.codex/sessions/**/rollout-*.jsonl`). Read: timestamps, working folder, Git branch, paths of edited files, and ticket keys found in messages. **Not stored:** the text of prompts and answers. Keys are extracted in memory and the text is discarded.
2. **Git branch names**: `feature/ACME-42-login` → ticket `ACME-42` (pattern `key_pattern` in `integrations/ticketing.yaml`; `#123` style for GitHub/GitLab/Azure).
3. **The person** (manual): meetings, calls, reviews, work outside an agent. `worklog add`.

AI sessions cover only part of a developer's day. That is why the draft is always confirmed and completed by the person: the automatic part removes the tedious bit, it does not pretend to be complete.

## How time is counted

- Consecutive events in the same session are joined; a gap longer than `idle_minutes` (15) is a pause and does not count.
- Each stretch is attributed to the project of the folder (vault project `repos`, the machine's `--map`, or the Git remote) and to the ticket of the branch, else to the last ticket key mentioned.
- Work inside the vault itself counts as `internal`.
- Daily totals per project+ticket are rounded up to `rounding_minutes` (15); entries under `min_minutes` are dropped.
- The note of each entry is that person's log lines of the day for the project, else the files edited.

## The daily flow

The `Stop` hook collects the current session every few minutes; `SessionEnd` collects it at the end. At the next session start the agent sees which days have unconfirmed drafts and offers to review them.

```bash
python3 _system/scripts/brain.py worklog draft [--date 2026-12-17]
python3 _system/scripts/brain.py worklog draft --set 2 --minutes 45 [--note "..."] [--ticket ACME-42]
python3 _system/scripts/brain.py worklog draft --drop 3
python3 _system/scripts/brain.py worklog add --project ACME-PORTAL --minutes 30 --ticket ACME-42 --note "Client call"
python3 _system/scripts/brain.py worklog confirm [--date ...]
python3 _system/scripts/brain.py worklog push [--date ...] [--dry-run]
```

Show the draft as a short table, ask "correct?", apply corrections, confirm. Never confirm on the person's behalf.

`worklog collect [--days 7]` re-reads all recent sessions: use it for agents without hooks, or to rebuild drafts.

## Pushing to the ticketing system

`worklog.push` in `integrations/ticketing.yaml`: `confirm` (default: push after confirmation, when asked), `auto` (the agent pushes right after confirm), `off` (hours stay in the vault).

| Provider | access: rest (brain.py pushes) | access: mcp / cli (the agent pushes) |
|---|---|---|
| Jira Cloud / Data Center | native worklog (`/rest/api/3|2/issue/{key}/worklog`) | `addWorklogToJiraIssue` |
| GitLab | note with `/spend` (native time tracking) | MCP/CLI equivalent |
| YouTrack | native work items | MCP equivalent |
| GitHub Issues | comment `⏱ worklog · 1h 30m · date · person` (no native time) | comment via MCP / `gh` |
| Linear | — | comment in the same format (no native time) |
| Azure DevOps | — | update `CompletedWork` / `RemainingWork` |
| custom / in-house | `POST rest.endpoint` with all entries | the system's `add_worklog` tool |

With MCP/CLI, `worklog push` prints the plan (entry id, issue key, minutes, date, note, author); execute each with the provider's tool, then:

```bash
python3 _system/scripts/brain.py worklog mark-pushed --date 2026-12-17 --ids 2026-12-17-mario-rossi-1,2026-12-17-mario-rossi-2
```

Entries without a ticket go to the project's `ticketing.default_issue`, else `worklog.internal_issue`, else stay in the vault only (reported as internal). Tokens come only from the environment variables named in `rest.token_env` / `rest.user_env`; never ask the user to paste a token into the chat.

Never push hours twice: pushed entries are marked and `confirm` refuses to redo a day that has pushed entries unless `--force` (which only adds the new ones).

## Reports

```bash
python3 _system/scripts/brain.py report --month 2026-12 [--project CODE] [--person ID] [--json]
```

Totals by project, person and ticket, budget used for projects with `budget_hours`, and how many entries are not pushed yet. The dashboard shows the same.

## Privacy and labour law

Automatic time tracking of employees is regulated in many countries. In the EU it is personal data (GDPR: purpose, minimisation, information to employees); in Italy remote monitoring of workers also falls under art. 4 of the Workers' Statute (L. 300/1970), which may require a union agreement or a labour-inspectorate authorisation. Before turning it on for a team, the company should check with its HR/legal advisor. The design helps:

- data minimisation: no conversation text, only time, folder, branch, ticket, files;
- raw data stays on the person's machine; only what they confirm reaches the vault;
- the person sees and corrects everything before it is shared;
- `worklog.enabled: false` (company) or `setup --worklog off` (one machine) turns collection off;
- hours are used for project accounting and planning, never to rank people.
