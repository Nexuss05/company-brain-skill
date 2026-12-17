# Bootstrap: a brain for a new company

Goal: in one session, the company has a vault with its rules, clients, projects and people, connected to its ticketing system and shared through Git; every colleague's agent can open it.

## 1. Ask once

Use the question round in `SKILL.md`. Two answers decide most of the rest:

- **Ticketing provider and access.** MCP is the default for Jira, Linear, GitHub, Azure DevOps and custom systems: the agent already speaks to it, nothing to store. REST (`--access rest`) is for pushing worklogs without an agent (cron, CI) and needs a token in an environment variable (cron or systemd timers on macOS and Linux, Task Scheduler on Windows). An in-house system is `custom`: see `ticketing/custom.md` for the contract it must expose.
- **Hosting.** `git` (a private repo on Bitbucket, GitHub or GitLab) is the default and the only one with history, review and conflict handling. `nas` is a shared folder without Git: simple, but one writer at a time and no history. `gcp-mcp` is Git plus a central read-only MCP server on Cloud Run. Details in `deploy.md`.

## 2. Create the vault

```bash
python3 <skill>/scripts/brain.py init ~/company-brain \
  --company "Example Software" --language en \
  --ticketing jira --site https://example.atlassian.net \
  --hosting git --git-init
python3 <skill>/scripts/brain.py setup --vault ~/company-brain --person <your-id>
```

On Windows (PowerShell) the same commands use `py` (or `python`) instead of `python3` and Windows paths, for example `py <skill>\scripts\brain.py init "$HOME\company-brain" …`. Everything else is identical on macOS, Windows and Linux; paths with spaces are fine when quoted.

`init` refuses a folder that is not empty. It writes:

- system files (rewritten by `update`): `CLAUDE.md`, `AGENTS.md`, `INDEX.md`, `README.md`, `_system/` (guides, templates, scripts, ticketing guides);
- company data (never overwritten): `brain.yaml`, `integrations/ticketing.yaml`, `company/*`, `playbooks/*`, `CODEOWNERS`, empty `clients/ projects/ people/ lessons/ worklog/`.

`setup` writes `~/.company-brain/config.json` on this machine (`%USERPROFILE%\.company-brain\config.json` on Windows): the vault path, who is working, and optional `--map PATH=CODE` for code folders whose remote does not match a project's `repos`.

## 3. Company settings (admin)

Edit with the user:

- `brain.yaml`: `admins` and `approvers` (person ids), `project_types`, `stale_status_days`, `sync.auto_push`.
- `company/overview.md`, `rules.md`, `engineering.md`, `security.md`, `onboarding.md`, `glossary.md`: replace the starter text with what the company actually does. Ask for their existing handbook, wiki pages or Confluence exports and condense them; don't invent rules.
- `company/phases.yaml`: rename or remove phases, keep the ids stable once projects use them.
- `company/skills.yaml`: the skill areas and the names people use for technologies.
- `playbooks/<type>.md`: one per project type; edit the starter checklists.
- `CODEOWNERS`: replace `@your-admin` with the admins' Git usernames.

## 4. People, clients, projects

From CSV (UTF-8, comma or semicolon separated, header row). Lists inside a cell use `;` or `|`:

```csv
name,role,areas,seniority,skills,capacity_h_week,can_pm,ticketing_user,git_user
Jane Doe,Backend developer,backend|devops,senior,python:5;fastapi:4;kubernetes:3,40,no,jane@example.com,jdoe
```

```csv
name,id,sector,country,status
Acme Corp,acme,retail,DE,active
```

```csv
name,client,type,pm,code,phase,repos,project_key,start,target_date
Customer Portal,acme,web-app,jane-doe,ACME-PORTAL,development,git@bitbucket.org:example/acme-portal.git,PORTAL,2026-09-01,2027-03-31
```

```bash
python3 _system/scripts/brain.py import people people.csv
python3 _system/scripts/brain.py import clients clients.csv
python3 _system/scripts/brain.py import projects projects.csv
```

Or one by one: `new-person`, `new-client`, `new-project` (`--team person:role:pct`, `--repo`, `--key`). Import order: people, clients, projects (projects reference both).

**From the ticketing system:** list the projects/boards with the provider's MCP (Jira: visible projects; Linear: teams and projects; GitHub/GitLab: repositories), propose a mapping to the user (which boards are client projects, which are internal), then create them with `new-project --key <KEY> --repo <url>`. Assignees of the last 90 days are candidates for people cards; ask before creating cards.

**Skills:** ask each person (or their lead) for 5–12 skills with a level 1–5. Levels: 1 aware · 2 assisted · 3 autonomous · 4 expert · 5 the company reference. Approved lessons later add evidence on top.

**Never put in a card:** salary, health, ID numbers, private address, performance ratings. `health` flags them.

## 5. Connect the ticketing system

Follow `ticketing/<provider>.md`. Typical MCP setup in Claude Code:

```bash
claude mcp add --transport http atlassian https://mcp.atlassian.com/v2/mcp     # Jira / Confluence
claude mcp add --transport http linear https://mcp.linear.app/mcp              # Linear
```

then authenticate with `/mcp`. Test with one read (find an issue by key). In `integrations/ticketing.yaml` check `provider`, `access`, `site`, `key_pattern`. In each project's `STATUS.md` set `ticketing.project_key` (and `default_issue` for work without a ticket, if the company wants one).

## 6. Share it

```bash
cd ~/company-brain
git add -A && git commit -m "Company brain: initial vault"
git remote add origin git@bitbucket.org:<workspace>/company-brain.git
git push -u origin main
```

Create the remote as **private**. Protect `main` and require code-owner review for protected paths (`deploy.md`). Ask before creating repositories or pushing: it is the user's call.

## 7. Check

```bash
python3 _system/scripts/brain.py digest
python3 _system/scripts/brain.py health
python3 _system/scripts/brain.py context --cwd ~/code/<some-project>   # what an agent will see there
```

## 8. Onboard colleagues

Each colleague, once:

```text
/plugin marketplace add Nexuss05/company-brain-skill
/plugin install company-brain@company-brain-skill
```

```bash
git clone git@bitbucket.org:<workspace>/company-brain.git ~/company-brain
python3 ~/company-brain/_system/scripts/brain.py setup --vault ~/company-brain --person <their-id>
```

From then on, in any project folder, the session starts with the company context; hours are collected and drafted; the vault syncs at start and end of sessions.

On Windows, Claude Code runs the plugin's hooks through Git Bash, which comes with Git for Windows; if a colleague has no Git Bash the hooks stay silent and they work as with an agent without hooks.

Agents without hooks (Codex, others): open the vault or point the agent to its `AGENTS.md`; run `brain.py worklog collect` at the end of the day (it reads Claude Code and Codex session logs) and `brain.py context` when starting work.

## Updating the skill later

When a new version of the skill is installed:

```bash
python3 <skill>/scripts/brain.py update --vault ~/company-brain
```

It rewrites system files only, adds data files that are missing, and bumps `brain_version`. Company data is never overwritten. Commit the result.
