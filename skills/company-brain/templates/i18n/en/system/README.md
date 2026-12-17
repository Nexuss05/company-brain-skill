# {{COMPANY}} Brain — guide for the team

This is our company's second brain: rules, clients, projects, people and best practices in one place, which every AI assistant (Claude, Codex, Cursor…) reads before helping you. You don't have to remember where things are or update documents by hand: tell the AI what happened and it keeps the brain current.

## What you can ask

- "Where are we on ACME-PORTAL?" · "What's late this week?" · "What do I have to do today?"
- "We moved to QA, two bugs still open" · "Client approved the designs" · "PRJ-142 merged"
- "Who can join ACME-PORTAL for 16 hours a week? We need Kubernetes"
- "Giulia takes over as PM of ACME-PORTAL"
- "Save this as a lesson" · "What are our practices for mobile apps?"
- "Show me my hours for yesterday" · "Add one hour of sprint planning to ACME-142"

## First time on your computer

1. Clone the vault (or open the shared folder) and install the Company Brain plugin in your AI assistant.
2. From the vault folder run once: `python3 _system/scripts/brain.py setup --person your-id` (your id is the name of your card in `people/`, e.g. `mario-rossi`). If you don't have a card, ask the AI to create it.
3. Open your project folders as usual: the assistant recognises the project and knows where it stands.

## How hours work

The assistant notes when you work with it, on which project and ticket (from your branch name). It never saves what you write. Every day you get a draft: you check it, add meetings or work done without the assistant, confirm, and only then it goes to the ticketing system. Details: `_system/guides/worklog.md`.

## Rules for everyone

- No passwords, tokens or keys in the brain: write where they are kept.
- Your card holds professional information only (role, skills, availability). Keep your skills honest and current.
- Never rename or delete projects or people: closed projects stay, with `phase: closed`.
- Company rules, playbooks and these instructions are changed by admins. Have an idea? Ask the AI to save it as a lesson: an approver will decide.

## For admins

- Settings: `brain.yaml` (admins, approvers, project types, Git sync), `integrations/ticketing.yaml`, `company/phases.yaml`, `company/skills.yaml`.
- Update the system parts (`CLAUDE.md`, `AGENTS.md`, `INDEX.md`, this file, `_system/`) from the skill: `brain.py update`. Company data are never touched.
- Weekly: `brain.py health` (stale or inconsistent notes), `brain.py lesson list --scope candidate` (lessons to decide), `brain.py dashboard`.
