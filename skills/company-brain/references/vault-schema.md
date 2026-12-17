# Vault schema

The front matter (YAML between `---` lines) is the machine truth read by scripts, hooks, dashboard and MCP server. The Markdown below it is for people and stays aligned. Wikilinks (`[[mario-rossi]]`) make the vault navigable in Obsidian.

## Layout

```text
<vault>/
├── CLAUDE.md, AGENTS.md      rules for AI agents (system)
├── INDEX.md                  task → files table (system)
├── README.md                 guide for people (system)
├── brain.yaml                company settings (protected)
├── CODEOWNERS                who reviews protected paths
├── company/                  overview, rules, engineering, security, onboarding, glossary, phases.yaml, skills.yaml
├── playbooks/<type>.md       checklists per project type + approved lessons (generated block)
├── integrations/ticketing.yaml
├── clients/<id>.md           client cards; _index.md generated
├── projects/<CODE>/          STATUS.md, LOG.md, decisions/ADR-NNNN-*.md, docs/, HANDOVER-*.md; _portfolio.md generated
├── people/<id>.md            employee cards; _roster.md and _skills-matrix.md generated
├── lessons/L-NNNN-*.md       lessons and practices
├── worklog/<YYYY-MM>/<person>.jsonl   confirmed hours
├── _system/                  guides, templates, scripts, VERSION (system, rewritten by update)
└── _dashboard/               generated HTML (git-ignored)
```

Ids: people and clients are lowercase slugs (`mario-rossi`, `acme`); project codes are uppercase (`ACME-PORTAL`); lessons `L-0001`; decisions `ADR-0001` per project.

## Project — `projects/<CODE>/STATUS.md`

| Field | Meaning |
|---|---|
| `code`, `name` | unique code, display name |
| `client` | client id, or `internal` |
| `type` | one of `project_types` (picks the playbook) |
| `phase` | id from `company/phases.yaml`, or `closed` / `on-hold` |
| `health` | `green` on track · `yellow` at risk · `red` off track |
| `pm` | person id of the current PM |
| `pm_history` | list of `{person, from, to}`; the open entry is the current PM |
| `team` | list of `{person, role, pct, from, to}`; `pct` = share of weekly capacity; drives load |
| `stack` | technologies (match skill names; feeds evidence and practice ranking) |
| `repos` | Git remotes; hooks map code folders to the project with them |
| `ticketing` | `{project_key, board, default_issue}` |
| `start`, `target_date` | dates `YYYY-MM-DD` |
| `milestones` | list of `{name, due, status}` (`open` / `done` / `late`) |
| `summary`, `next_step`, `blockers` | one line each; `blockers` is a list |
| `budget_hours` | optional; reports show % used |
| `updated` | last time someone confirmed the status; health flags it when old |

`LOG.md`: newest line first under the marker `<!-- brain:log -->`, format `- YYYY-MM-DD · person · TICKET|— · what happened`. Written by `brain.py log`. Read with head/grep.

## Person — `people/<id>.md`

| Field | Meaning |
|---|---|
| `id`, `name`, `role` | slug, full name, job title |
| `seniority` | junior · mid · senior · lead |
| `areas` | skill areas from `company/skills.yaml` |
| `skills` | map `skill: level` (1–5) |
| `capacity_h_week` | default 40; part-time people lower it |
| `other_load_pct` | load outside projects (pre-sales, internal duties) |
| `unavailable` | list of `{from, to, reason}`: leave, training (reason optional, never medical details) |
| `can_pm` | may be proposed as PM |
| `ticketing_user`, `git_user` | account on the ticketing system / Git host |
| `languages`, `location`, `joined` | optional, work-related only |
| `active` | false when someone leaves (cards are kept for history) |

Projects of a person are a generated block in the card. Allocation lives only in project `team` entries, never in the card.

## Client — `clients/<id>.md`

`id`, `name`, `status` (prospect · active · paused · former), `sector`, `country`, `account_manager` (person id), `contacts` (names and roles; business contact details only), `contracts` (type and period, no amounts unless the company wants them), `since`, `updated`. Projects are a generated block.

## Lesson — `lessons/L-NNNN-<slug>.md`

`id`, `title`, `author`, `project`, `type`, `tags`, `skills`, `scope` (candidate · project · playbook · company · archived), `created`, `approved_by`, `approved`, `evidence` (PRs, tickets, incidents). Body: **When** / **Do** / **Why** / **Example**.

## Decision — `projects/<CODE>/decisions/ADR-NNNN-<slug>.md`

`id`, `title`, `project`, `status` (proposed · accepted · superseded · rejected), `date`, `deciders`, `supersedes`. Body: context, options, decision, consequences.

## Worklog — `worklog/<YYYY-MM>/<person>.jsonl`

One JSON object per line: `id`, `date`, `person`, `project`, `ticket`, `minutes`, `note`, `source` (auto · manual), `pushed`, `pushed_at`. Written only by `worklog confirm` and `mark-pushed`. Raw sessions and drafts stay on the person's machine in `~/.company-brain/`.

## Generated files

`projects/_portfolio.md`, `people/_roster.md`, `people/_skills-matrix.md`, `clients/_index.md`, and blocks between `<!-- brain:NAME:start -->` and `<!-- brain:NAME:end -->` (projects in people/client cards, approved lessons in playbooks and `company/rules.md`). `brain.py digest` rewrites them; edits by hand are lost.

## Settings

- `brain.yaml`: `company`, `language`, `hosting`, `sync`, `admins`, `approvers.company|playbook`, `project_types`, `staffing.weights|window_days`, `stale_status_days`, `context.practices|show_outside_projects`, `protected`.
- `integrations/ticketing.yaml`: `provider`, `access`, `site`, `key_pattern`, `worklog.enabled|push|idle_minutes|rounding_minutes|min_minutes|internal_issue`, `rest.api_version|endpoint|token_env|user_env`.
- `~/.company-brain/config.json` (per machine, not in the vault): `vault`, `person`, `repos` (folder → project code), `worklog.enabled`.
