# Governance: roles, protected files, personal data

## Roles

| Role | Where it is set | Can |
|---|---|---|
| Everyone | has a card in `people/` and access to the repository | update projects they work on, log, propose lessons, confirm their own hours |
| PM | `pm` of a project | everything on their project; promote lessons to `project` scope; run handovers |
| Approver (playbook) | `brain.yaml → approvers.playbook` (tech leads) | promote lessons to playbooks |
| Approver (company) | `brain.yaml → approvers.company` | promote lessons to company rules |
| Admin | `brain.yaml → admins` + `CODEOWNERS` | change protected files: settings, company rules, playbooks, integrations, AI instructions |

Who is speaking is the `person` in `~/.company-brain/config.json`, set once per machine. It is a convenience, not authentication: real enforcement is repository permissions, branch protection and code-owner review on the Git host.

## Protected files

`brain.yaml → protected` (default: `CLAUDE.md`, `AGENTS.md`, `INDEX.md`, `README.md`, `brain.yaml`, `_system/`, `company/`, `integrations/`, `playbooks/`).

- The PreToolUse hook denies agent edits to these paths when the person on the machine is not an admin, with a message that suggests a lesson or a pull request instead.
- `CODEOWNERS` + branch protection make admins review any change to them on the Git host.
- `brain.py update` rewrites system files (`CLAUDE.md`, `AGENTS.md`, `INDEX.md`, `README.md`, `_system/`) from the skill: company-specific instructions belong in `company/rules.md` and `company/engineering.md`, which `update` never touches.

## Personal data

The vault describes people at work. Keep it to what planning needs:

- **Yes:** name, role, seniority, areas, skills and levels, weekly capacity, planned unavailability (dates only), work location/time zone, ticketing and Git usernames, projects, lessons, confirmed hours.
- **No:** salary, contract terms, health or medical reasons for absence, family situation, ID or tax numbers, private address or phone, performance ratings, disciplinary notes. `health` reports such fields in cards as errors.

Under GDPR (and similar laws) the company is the controller: it should tell employees what the brain holds and why, give each person access to their own card, and remove or anonymise cards when required (set `active: false` and strip personal fields; history in Git may also need rewriting if a removal is legally required, which is an admin task).

Clients: business contacts only (name, role, company email if needed). No personal data of the client's customers or end users, ever: those belong in the client's systems, not in notes.

## Automatic time tracking

See `worklog.md` → *Privacy and labour law*. In short: minimised data, local raw data, confirmation by the person, an off switch, and no productivity ranking. The company checks the legal basis (in Italy, art. 4 of the Workers' Statute) before enabling it for employees.

## Secrets

Never in the vault: passwords, API tokens, private keys, connection strings, `.env` content. Ticketing tokens live in environment variables or the OS keychain, named in `integrations/ticketing.yaml` (`token_env`). `health` scans notes for common secret patterns. If one is committed: rotate it first, then remove it from history.

## Deleting things

Nothing is deleted in normal work: projects go to `phase: closed`, people to `active: false`, lessons to `scope: archived`, decisions to `superseded`. History is the brain's memory.
