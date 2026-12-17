---
name: company-brain
description: "Use to create, run or query the shared second brain of a software house: one Git/Markdown vault (Obsidian-compatible) with company rules, clients, projects and their phases (discovery, design, development, QA, UAT, release, maintenance), employee cards with skills and seniority, PM assignments and handovers, best practices learned from colleagues, and hours worked. Covers setting up a new company brain (asks which ticketing system: Jira/Atlassian, Linear, GitHub Issues, GitLab, Azure DevOps, YouTrack or an in-house system), importing people and projects, keeping project status and logs current, suggesting who can join a project (skills, workload, past experience), recording and promoting lessons into playbooks, automatic worklogs from AI sessions confirmed by the person and pushed to the ticketing system, PM changes, health checks, a dashboard, a read-only MCP server, and deploying the vault on Bitbucket/GitHub/GitLab, a NAS or Google Cloud."
---

# Company Brain

A **company brain** is one Git repository of Markdown notes that holds what a software house knows: rules, clients, projects, people, skills, practices, hours. Any AI agent that opens it knows the company in a few hundred tokens, keeps it current while people work, and connects it to the ticketing system. Answer in the user's language.

There are two situations. Find out which one first:

1. **There is no brain yet** → build one with the user: *Bootstrap* below.
2. **A brain exists** (a folder with `brain.yaml`, `projects/`, `people/`; or `~/.company-brain/config.json` points to it) → work inside it. Its own `CLAUDE.md` / `AGENTS.md` is the rulebook: read it, then `INDEX.md`, and follow them. The vault carries its own copy of the scripts in `_system/scripts/`.

All commands below use `python3 <skill>/scripts/brain.py`, where `<skill>` is this skill's folder. Inside a vault, `python3 _system/scripts/brain.py` is the same program. Python 3.8+ standard library only, on macOS, Linux and Windows (`py` instead of `python3` on Windows). `brain.py --help` lists every command.

**Routing.** Read only what the task needs:

| If the user wants to… | Read |
|---|---|
| set up a brain for their company, import people/projects, connect ticketing, onboard colleagues | `references/bootstrap.md` |
| know which file holds what, or the fields of a project, person, client, lesson | `references/vault-schema.md` |
| track hours from AI sessions, confirm them, push them to the ticketing system | `references/worklog.md` |
| capture a practice from one person and spread it to the others | `references/best-practices.md` |
| find who can join a project, who is free, who knows a technology | `references/staffing.md` |
| connect a specific ticketing system | `references/ticketing/<provider>.md` (jira, linear, github, gitlab, azure-devops, youtrack, custom) |
| host the vault (Bitbucket, GitHub, GitLab, NAS, Google Cloud) and protect it | `references/deploy.md` |
| decide who can change what, handle personal data, comply with labour rules | `references/governance.md` |
| give the brain to tools and people without the vault: central read-only MCP server | `references/mcp-server.md` |
| see the portfolio, load and hours on one page | `references/dashboard.md` |

## Bootstrap (no brain yet)

Ask only what is missing, in **one** round (use your question tool, e.g. AskUserQuestion, with these choices):

| Question | Choices (default first) |
|---|---|
| Company name | free text |
| Language of the vault notes | English · Italian (the skill itself stays English) |
| Ticketing system | Jira (Atlassian) · Linear · GitHub Issues · GitLab · Azure DevOps · YouTrack · in-house / custom · none for now |
| How the AI reaches it | the provider's MCP server (recommended) · REST with a token · CLI |
| Where the vault lives | Git repo on Bitbucket / GitHub / GitLab (recommended; Bitbucket if they use Atlassian) · NAS share · Git + central MCP server on Google Cloud Run |
| Folder for the vault on this machine | e.g. `~/company-brain` |
| Who are the admins (can change company rules) | person names |
| Existing data to import | CSV/spreadsheet of people, clients, projects · from the ticketing system · start empty |

Then, following `references/bootstrap.md`:

1. `brain.py init <folder> --company "<name>" --language en|it --ticketing <provider> [--access mcp|rest|cli] [--site URL] --hosting git|nas|gcp-mcp --git-init`
2. `brain.py setup --vault <folder> --person <their-id>`: this machine now knows the vault and who is working.
3. Put the admins in `brain.yaml` (`admins`, `approvers`) and in `CODEOWNERS`.
4. Import or create people, clients, projects (`import people|clients|projects <csv>`, or `new-person`, `new-client`, `new-project`). Ask for skills with levels 1–5: they drive staffing.
5. Connect the ticketing system with the provider guide; test it with one read (find an issue).
6. Create the remote repository, push, protect the main branch (`references/deploy.md`).
7. `brain.py digest` and `brain.py health`; fix what health reports.
8. Tell the user how colleagues join: install the plugin, clone the vault, run `setup --person <id>`.

## Working in an existing brain

The vault's `CLAUDE.md` says how. In short:

- **Context is cheap by design.** Session start gives you who is working, the project of the current folder (phase, health, PM, next step, ticket from the branch) and the team practices that fit. For the rest read `projects/_portfolio.md`, `people/_roster.md` and only the files `INDEX.md` points to.
- **Keep it current as work happens.** News about a project → update its `STATUS.md` front matter, add a line with `brain.py log`. Decisions → `brain.py decision`. Phase or PM change → front matter + `digest` / `handover`.
- **Hours:** drafts from AI sessions are confirmed by the person (`worklog draft` → `confirm` → `push`).
- **Practices:** propose `lesson add` when something worth repeating appears; approvers promote.
- **Staffing:** `staffing suggest|load|who-knows`; you suggest, people decide.

## Your defaults

These are the defaults the bootstrap proposes. Change any of them with the user; they are stored in the vault (`brain.yaml`, `integrations/ticketing.yaml`, `company/phases.yaml`, `company/skills.yaml`).

| Key | Default |
|---|---|
| Phases | discovery → analysis → design → development → qa → uat → release → maintenance, plus closed and on-hold |
| Project types | web-app, mobile-app, backend-api, ai-ml, data-pipeline, security-audit, devops-platform, maintenance (one playbook each) |
| Skill areas | frontend, backend, fullstack, mobile, ai, data, devops, security, qa, design, pm |
| Skill levels | 1 aware · 2 assisted · 3 autonomous · 4 expert · 5 reference for the company |
| Staffing weights | skills 0.5 · availability 0.3 · experience 0.2; measured load over 14 days |
| Weekly capacity | 40 h per person (per-person override) |
| Worklog | on; idle gaps over 15 min don't count; rounding 15 min; push after confirmation |
| Stale status | a project whose STATUS is older than 14 days is flagged |
| Git sync | pull at session start, commit at session end, push if `auto_push: true` |
| Project codes | `CLIENT-PROJECT`, uppercase, e.g. `ACME-PORTAL` |

## Ground rules

- **Suggest, never assign.** Staffing output is advice with reasons; the PM or management decides. Never rank people by hours worked or "productivity".
- **Hours leave only after the person confirms them** (unless the company set `worklog.push: auto`). Never invent or pad hours. Never store the text of conversations in the worklog: timestamps, folders, branch, ticket keys and file paths only.
- **Protected files are for admins.** `brain.yaml`, `company/`, `playbooks/`, `integrations/`, `CLAUDE.md`, `_system/` change only when an admin asks. For others, write a lesson or open a pull request. A hook enforces this on non-admin machines.
- **No secrets and no sensitive personal data in the vault.** No passwords, tokens, salaries, health information, ID numbers or private addresses. Tokens live in environment variables or the OS keychain, named in `integrations/ticketing.yaml`.
- **Writes to the ticketing system are the user's call** the first time in a session: show what will be created, transitioned or logged, then do it. Read freely.
- **The front matter is the truth** for scripts, dashboard and MCP server; the page below it stays aligned. Generated files (`_portfolio.md`, `_roster.md`, `_skills-matrix.md`, `clients/_index.md`, blocks marked `brain:`) are never edited by hand: run `digest`.
- **Real names only.** Log lines, lessons and worklog entries carry the person's id, never "AI" or "the team".
- **Change only what was asked.** If you notice something else (a stale project, an overloaded person), say so and ask.

## What Claude will not do

- Assign people to projects, change allocations or PMs on its own initiative.
- Push hours nobody confirmed, or edit hours already pushed.
- Store prompts, conversation text, secrets or sensitive personal data in the vault.
- Promote its own lesson to a company rule, or change company rules for someone who is not an admin.
- Delete projects, people or history: projects are closed (`phase: closed`), people are deactivated (`active: false`).
- Publish the vault anywhere or make the MCP server public without authentication.
