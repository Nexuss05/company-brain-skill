<p align="center">
  <img src="assets/banner.png" alt="Company Brain, an AI agent skill that gives a software house one shared second brain: projects, people, skills, practices and hours" width="100%">
</p>

<p align="center">
  <img alt="English" src="https://img.shields.io/badge/English-7c48ff?style=for-the-badge">
  <a href="README.it.md"><img alt="Italiano" src="https://img.shields.io/badge/Italiano-555?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Claude Code skill" src="https://img.shields.io/badge/Claude%20Code-skill%20%2B%20plugin-8A5CFF">
  <img alt="Ticketing" src="https://img.shields.io/badge/ticketing-Jira%20%7C%20Linear%20%7C%20GitHub%20%7C%20GitLab%20%7C%20Azure%20DevOps%20%7C%20YouTrack%20%7C%20custom-black">
  <img alt="Python standard library" src="https://img.shields.io/badge/python-3.8%2B%20stdlib%20only-3776AB">
  <img alt="macOS, Windows, Linux" src="https://img.shields.io/badge/runs%20on-macOS%20%7C%20Windows%20%7C%20Linux-555">
  <a href="https://github.com/Nexuss05/company-brain-skill/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/Nexuss05/company-brain-skill/actions/workflows/test.yml/badge.svg"></a>
</p>

# Company Brain: a shared second brain for software houses (Claude Code, Codex, Cursor, Copilot…)

**An [Agent Skill](https://agentskills.io) and Claude Code plugin that builds and runs one shared brain for a small or mid-sized software house: company rules, clients, projects and their phases, employee cards with skills, PM changes, best practices learned from colleagues, and hours worked, all in a Git repository of Markdown notes connected to your ticketing system.**

Every AI agent that opens it knows the whole company in a few hundred tokens: who works on what, where each project stands, who knows Kubernetes and has time next week, what the team learned last time it built something similar. While people work, the agent keeps it current and turns AI sessions into worklogs that each person confirms before they reach Jira (or whatever you use).

Each company creates its own brain from the skill. The skill is generic; your vault is yours.

| The brain knows | And connects to |
|---|---|
| Company rules, engineering and security standards, onboarding | **Jira** (Atlassian Rovo MCP or REST) |
| Clients and their projects | **Linear**, **GitHub Issues**, **GitLab** |
| Project phases: discovery → design → development → QA → UAT → release → maintenance | **Azure DevOps**, **YouTrack** |
| Employee cards: role, seniority, skills 1–5, capacity, leave | **Your in-house ticketing system** (a 7-operation contract) |
| PMs per project, with history and handover notes | **Git hosting**: Bitbucket, GitHub, GitLab, or a NAS |
| Best practices per project type, with the person who found them | **Google Cloud Run** for a central read-only MCP server |
| Confirmed hours per person, project and ticket | **Obsidian** for browsing the notes |

## What it does

- **Bootstrap in one session:**
  - asks the company name, the language of the notes (English or Italian), which ticketing system you use and how to reach it, where the vault lives;
  - creates the vault: rules, phases, skill taxonomy, playbooks per project type, AI instructions;
  - imports people, clients and projects from CSV or from the ticketing system.
- **Context with very few tokens:**
  - a session that starts in a code folder gets who is working, the project of that folder (phase, health, PM, next step, blockers), the ticket from the Git branch, and the team practices that fit;
  - generated digests (`_portfolio.md`, `_roster.md`, skills matrix) give the whole company in one read;
  - `INDEX.md` tells the agent which single file answers each kind of question.
- **Projects stay current:** status in YAML front matter (the machine truth), a one-line-per-event log, decisions as ADRs, phases with gates, stale-status warnings.
- **Staffing suggestions with reasons:**
  - "who can join this project?" ranks people by skills (declared level plus evidence from their work), availability (declared allocation vs confirmed hours, leave) and experience (same project, client or type);
  - open tickets from the ticketing system can be added to the load;
  - it suggests; people decide. It never ranks anyone by productivity.
- **PM changes:** PM history per project and a pre-filled handover note (snapshot, open decisions, recent log) the agent completes with risks and first-week priorities.
- **Best practices that travel:** a lesson found by one engineer is recorded with its author, promoted by a tech lead to the playbook of that project type, and shown to the next colleague who starts the same kind of work, with credit.
- **Hours without timesheets:**
  - AI sessions (Claude Code, Codex) become a daily draft per person: time, project from the folder, ticket from the branch. The text of conversations is never stored;
  - the person corrects and confirms it; only confirmed hours go to the vault;
  - push to Jira worklogs, GitLab `/spend`, YouTrack work items, GitHub/Linear comments, Azure DevOps fields or your own endpoint.
- **Health check** for stale statuses, missing PMs, overloaded people, overdue milestones, old lesson candidates, secrets and sensitive data in notes.
- **Dashboard:** one HTML page with the portfolio by phase, team load, hours vs budget, pending lessons and health.
- **Central read-only MCP server** for people and tools without the vault, deployable on Cloud Run.
- **Governance:** protected files for admins (enforced by a hook and by `CODEOWNERS`), Git sync at session start and end, no secrets or sensitive personal data in the vault.

### How it fits together

<p align="center">
  <img src="assets/how-it-works.png" alt="How Company Brain works: the vault in Git holds company, clients, projects, people, playbooks, lessons and worklog; agent hooks give context at session start and collect hours; confirmed hours go to the ticketing system; a read-only MCP server and a dashboard serve everyone else" width="100%">
</p>

### The dashboard

<p align="center">
  <img src="assets/dashboard.png" alt="Company Brain dashboard in dark theme: summary tiles, active projects by phase with health and next step, team load against capacity (sample data of a fictional company)" width="100%">
</p>

## Install

<p align="center"><img src="assets/install.png" alt="Install the skill in Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, Windsurf or as a single file" width="100%"></p>

### Option A: as a Claude Code plugin (recommended)

The plugin adds the hooks: context at session start, worklog collection, Git sync, protection of company files.

In Claude Code:
```
/plugin marketplace add Nexuss05/company-brain-skill
/plugin install company-brain@company-brain-skill
```
Or from a terminal:
```bash
claude plugin marketplace add Nexuss05/company-brain-skill
claude plugin install company-brain@company-brain-skill
```
Updates arrive with `/plugin marketplace update`. The hooks do nothing until you run `setup` on that machine, so installing it is safe.

### Option B: copy the skill folder

macOS and Linux:
```bash
git clone https://github.com/Nexuss05/company-brain-skill.git
mkdir -p ~/.claude/skills
cp -R company-brain-skill/skills/company-brain ~/.claude/skills/
```
Windows (PowerShell):
```powershell
git clone https://github.com/Nexuss05/company-brain-skill.git
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse company-brain-skill\skills\company-brain "$HOME\.claude\skills\"
```
Without the plugin there are no hooks: the agent follows the vault's `CLAUDE.md`, and you run `brain.py worklog collect` at the end of the day.

### Option C: Claude.ai (web and desktop apps)

1. Download `company-brain.zip` from the [latest release](https://github.com/Nexuss05/company-brain-skill/releases/latest). It contains the `company-brain/` folder with `SKILL.md`, `references/`, `templates/` and `scripts/`.
2. In Claude, open the Skills settings (Customize → Skills), choose **Upload a skill** and select the zip. Code execution must be enabled.

Useful there to design the brain, draft rules and playbooks, or query an uploaded vault; day-to-day work on the vault needs an agent with file access (options A, B, D, E).

### Option D: OpenAI Codex plugin

```bash
codex plugin marketplace add Nexuss05/company-brain-skill
```
Then open Codex, run `/plugins`, pick **Company Brain** and install it. Start a new thread and use `$company-brain`, or just ask to set up the company brain. In a vault, Codex reads `AGENTS.md`.

### Option E: Cursor, GitHub Copilot, Gemini CLI and other agents

The skill follows the open [Agent Skills](https://agentskills.io) format (`SKILL.md` + folders). The easiest way to install it into any agent is the [`skills`](https://github.com/vercel-labs/skills) CLI:

```bash
npx skills add Nexuss05/company-brain-skill              # asks which agents you use
npx skills add Nexuss05/company-brain-skill -g -a codex  # one agent, for all projects
```

Manual install is just copying `skills/company-brain/` into the agent's skills folder:

| Agent | All projects | One project |
|---|---|---|
| OpenAI Codex | `~/.codex/skills/` | `.agents/skills/` |
| Cursor | `~/.cursor/skills/` | `.agents/skills/` |
| GitHub Copilot | `~/.copilot/skills/` | `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.agents/skills/` |
| Windsurf | `~/.codeium/windsurf/skills/` | `.windsurf/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.agents/skills/` |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |

The paths come from the `skills` CLI and change as agents evolve, so check your agent's docs if one isn't picked up.

### Option F: ChatGPT, Gemini and any other AI (single file)

For assistants that don't read skill folders, download **[`dist/company-brain.md`](dist/company-brain.md)**: the workflow and every reference in one file. Add it as knowledge to a custom GPT, a Gemini Gem or a Claude Project, or paste it into a rules file, to design and query a company brain. Creating and updating the vault needs the scripts, so use an agent with file access for that.

### Every colleague, once

After the brain exists, each person installs the plugin (or the skill), clones the vault and tells the machine who they are:

```bash
git clone git@bitbucket.org:<workspace>/company-brain.git ~/company-brain
python3 ~/company-brain/_system/scripts/brain.py setup --vault ~/company-brain --person <their-id>
```
On Windows, in PowerShell, `py` (or `python`) takes the place of `python3`:
```powershell
git clone git@bitbucket.org:<workspace>/company-brain.git "$HOME\company-brain"
py "$HOME\company-brain\_system\scripts\brain.py" setup --vault "$HOME\company-brain" --person <their-id>
```

## Use it

<p align="center"><img src="assets/use-it.png" alt="Example chat: asking who can join a project for two weeks of Kubernetes and Terraform work; the skill answers with ranked people and the reasons" width="100%"></p>

Just ask, for example:
- *"set up a company brain for our software house"*;
- *"import our people and projects from this spreadsheet"*;
- *"who can join the payments project for two weeks of Kubernetes work?"*;
- *"who is free next week?"* · *"who knows LLM evaluation?"*;
- *"where are we with the customer portal?"*;
- *"Sara takes over as PM of the clinical assistant from Monday"*;
- *"remember this for next time: rotate refresh tokens on every use"*;
- *"show me yesterday's hours"* · *"push my hours to Jira"*;
- *"what's stale in the brain?"* · *"open the dashboard"*.

The skill loads automatically when it fits the request. You can also call it directly: `/company-brain` (as a plugin: `/company-brain:company-brain`).

The first time, Claude asks for the company's **defaults**: name, language of the notes, ticketing system and access, hosting, admins. They are stored in the vault (`brain.yaml`, `integrations/ticketing.yaml`), not in the skill. The skill itself contains no company data.

### What Claude will *not* do on its own

These stay with you, by design:
- assigning people to projects or changing allocations and PMs;
- pushing hours nobody confirmed, or touching hours already pushed;
- storing conversation text, secrets or sensitive personal data (salaries, health, ID numbers) in the vault;
- promoting lessons to company rules, or changing company rules for non-admins;
- deleting projects, people or history (they are closed, deactivated, archived);
- creating repositories, deploying the MCP server or publishing anything.

## Structure

```
.claude-plugin/               Claude Code plugin + marketplace manifests
.codex-plugin/, .agents/      Codex plugin + marketplace manifests (agents/openai.yaml: Codex UI)
hooks/                        session-start context, edit guard, worklog collection, Git sync
mcp-server/                   Dockerfile and guide for the central read-only MCP server (Cloud Run)
dist/                         single-file version + zip (built by scripts/build-dist.sh)
tests/                        end-to-end tests (python3 -m unittest)
assets/                       README images; their HTML sources and render script in assets/src/
skills/company-brain/
  SKILL.md                    the workflow (always loaded)
  references/
    bootstrap.md              creating a company brain, imports, onboarding colleagues
    vault-schema.md           every folder and front-matter field
    worklog.md                hours from AI sessions, confirmation, push, privacy
    best-practices.md         lessons: capture, promotion, surfacing
    staffing.md               scores, load, using ticketing data
    deploy.md                 Bitbucket / GitHub / GitLab, Cloud Run, NAS
    governance.md             roles, protected files, personal data, secrets
    mcp-server.md             central read-only MCP server
    dashboard.md              the HTML dashboard
    ticketing/                jira, linear, github, gitlab, azure-devops, youtrack, custom
  templates/                  the vault the skill creates (system files, data, en + it)
  scripts/
    brain.py                  the CLI: init, update, setup, status, log, staffing, lesson, handover, worklog, report, dashboard…
    mcp_server.py             read-only MCP server (stdio + HTTP)
    brainlib/                 the library behind them (standard library only)
```
Claude reads only the reference files that apply to the request in front of it. A vault carries its own copy of `scripts/` in `_system/scripts/`.

## Requirements

- **Python 3.8 or later** (standard library only; nothing to `pip install`) and **Git**. That's all, on every system:

  | System | Install Python and Git | Run the scripts with |
  |---|---|---|
  | macOS | `brew install python git` (or the python.org installer and `xcode-select --install`) | `python3` |
  | Windows 10 / 11 | `winget install Python.Python.3.13 Git.Git` | `py` (or `python`) |
  | Ubuntu / Debian | `sudo apt install python3 git` | `python3` |
  | Arch / Manjaro | `sudo pacman -S python git` | `python3` |
  | Fedora / RHEL | `sudo dnf install python3 git` | `python3` |

  On Windows, Git for Windows also installs **Git Bash**, which Claude Code uses to run the plugin's hooks. Without it Claude Code falls back to PowerShell and the hooks stay silent; everything else works, and you collect hours with `brain.py worklog collect`. Notes are always written with Unix line endings and the vault ships a `.gitattributes`, so colleagues on different systems never see spurious changes.
- An AI agent: Claude Code for the full experience (hooks), or any agent that reads Agent Skills.
- Optional:
  - the MCP server of your ticketing system (e.g. Atlassian Rovo MCP for Jira) or a REST token;
  - [Obsidian](https://obsidian.md) to browse the vault;
  - Docker and the Google Cloud CLI for the central MCP server.

## Contributing

Issues and pull requests are welcome. Use the **Skill feedback** issue form for wrong suggestions, missing ticketing systems or confusing steps. Run `python3 -m unittest discover -s tests` before opening a pull request. Every pull request runs the tests on macOS, Windows and Ubuntu (Python 3.8 to 3.13); `main` is protected and changes are merged after the maintainer's review. See [SECURITY.md](SECURITY.md) for reporting security problems privately.

## Disclaimer

Not affiliated with Anthropic, OpenAI, Atlassian, Linear, GitHub, GitLab, Microsoft, JetBrains, Google or Obsidian. Ticketing APIs and MCP servers change over time; trust their documentation. Automatic time tracking of employees is regulated in many countries (GDPR in the EU; in Italy also art. 4 of the Workers' Statute): check with your HR or legal advisor before enabling it. Nothing here is legal advice.

## License

MIT. See [LICENSE](LICENSE).

---

<sub>Keywords: company second brain, software house knowledge base, team knowledge management, Obsidian vault for companies, Markdown knowledge base Git, AI context for companies, project portfolio, project phases, employee skills matrix, skills inventory, resource planning, staffing suggestions, team workload, capacity planning, PM handover, best practices playbook, lessons learned, engineering playbook, automatic time tracking, worklog from AI sessions, Jira worklog, Jira MCP, Atlassian Rovo MCP, Linear, GitHub Issues, GitLab time tracking, Azure DevOps, YouTrack, in-house ticketing, MCP server, Model Context Protocol, Cloud Run, Bitbucket, NAS, Agent Skills, SKILL.md, Claude Code skill, Claude Code plugin, Claude Code hooks, Codex skill, Cursor skill, GitHub Copilot skill, Gemini CLI skill, ChatGPT instructions, Anthropic.</sub>
