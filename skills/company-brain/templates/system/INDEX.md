# Index — what to read for each task

> Loaded automatically with `CLAUDE.md`. Find the task, read the files in that order, nothing else. Paths start at the vault root. If a folder appears, disappears or changes role, update this table in the same change (admins only: this file is protected).

## 1. What do I read? (by task)

| You are asked to… | Read, in this order | Write in |
|---|---|---|
| Say where a project is, what's next, what's late | `projects/<CODE>/STATUS.md` (front matter first) | `STATUS.md`, `LOG.md` |
| Give an overview of all projects or the whole company | `projects/_portfolio.md` → `people/_roster.md` | — |
| Record something that happened on a project | `projects/<CODE>/STATUS.md` → `_system/guides/working-on-a-project.md` | `STATUS.md`, `brain.py log` |
| Move a project to another phase | `company/phases.yaml` → `_system/guides/phases.md` → `STATUS.md` | `STATUS.md`, `brain.py log` |
| Start a new project | `_system/guides/working-on-a-project.md` → `clients/<id>.md` | `brain.py new-project` |
| Add or update a client | `clients/_index.md` | `brain.py new-client`, `clients/<id>.md` |
| Add or update an employee, their skills or availability | `_system/guides/people-cards.md` → `company/skills.yaml` | `brain.py new-person`, `people/<id>.md` |
| Find who can join a project, who is free, who knows X | `_system/guides/staffing.md` → `people/_roster.md` → `people/_skills-matrix.md` | `brain.py staffing …` (read only) |
| Change the PM of a project | `_system/guides/handover.md` → `STATUS.md` → head of `LOG.md` | `brain.py handover` |
| Record or promote a best practice | `_system/guides/lessons.md` → `playbooks/<type>.md` | `brain.py lesson …` |
| Know the practices for a kind of project | `playbooks/<type>.md` | — |
| Know company rules (coding standards, git flow, DoD, security) | `company/rules.md` → `company/engineering.md` → `company/security.md` | protected: admins only |
| Onboard a new employee | `company/onboarding.md` → `company/overview.md` | `people/<id>.md` |
| Hours, worklog, push to ticketing | `_system/guides/worklog.md` → `integrations/ticketing.yaml` | `brain.py worklog …` |
| Work with tickets (search, create, transition, comment) | `_system/guides/ticketing.md` → `_system/guides/ticketing/<provider>.md` | the ticketing system |
| Record an architectural or product decision | `_system/templates/decision.md` | `projects/<CODE>/decisions/ADR-NNNN-<slug>.md` |
| Check what is broken or stale in the vault | — | `brain.py health` |
| Monthly hours report | — | `brain.py report --month YYYY-MM` |
| Change how the brain works (rules, templates, phases) | `README.md` («For admins») | protected: admins only |

## 2. The folders

| Path | What it holds | Who writes |
|---|---|---|
| `CLAUDE.md`, `AGENTS.md`, `INDEX.md` | Instructions for the AI (`AGENTS.md` is the same text for Codex, Cursor and other agents) | update from the skill |
| `README.md` | Guide for people | update from the skill |
| `brain.yaml` | Company settings: name, language, hosting, admins, approvers, project types, protected files | admins |
| `company/` | Who we are, company rules, engineering standards, security policy, onboarding, glossary, `phases.yaml`, `skills.yaml` | admins |
| `people/` | One card per employee (`<id>.md`); `_roster.md` and `_skills-matrix.md` are generated | everyone (own card), PMs |
| `clients/` | One card per client (`<id>.md`); `_index.md` is generated | PMs, management |
| `projects/<CODE>/` | `STATUS.md` (where we are), `LOG.md` (what happened), `decisions/` (ADRs), `HANDOVER-*.md`, `docs/` | the project team |
| `projects/_portfolio.md` | One line per project, generated | `brain.py digest` |
| `playbooks/` | Best practices per project type; the "Approved lessons" block is generated | admins, tech leads |
| `lessons/` | One file per lesson (`L-0001-<slug>.md`), from candidate to company rule | everyone proposes, approvers promote |
| `worklog/<YYYY-MM>/<person>.jsonl` | Confirmed worklog entries, one file per person per month | `brain.py worklog confirm` |
| `integrations/ticketing.yaml` | Which ticketing system, how ticket keys look, worklog policy | admins |
| `_system/` | Guides, note templates, the scripts (`_system/scripts/brain.py`); rewritten by every update | update from the skill |
| `_dashboard/` | Generated HTML dashboard (not in Git) | `brain.py dashboard` |

Never write company data into `_system/`: the next update overwrites it.

## 3. Priority when rules disagree

Explicit request of the client in the contract → project decisions (`projects/<CODE>/decisions/`) → project lessons → playbook of the project type → company rules → general good practice.
