# Best practices: learn from one person, help the next

A practice that one engineer discovered (how they structure a migration, a review comment that keeps coming back, the trick that halved a build) should reach the colleague who starts the same kind of work next month, at the moment they need it, with credit to who found it.

## The lifecycle

```text
candidate ──► project ──► playbook ──► company
    │            │            │
    └────────────┴────────────┴──► archived
```

| Scope | Meaning | Who approves |
|---|---|---|
| candidate | proposed, not yet validated | anyone can propose |
| project | valid for this project | the project PM or a tech lead |
| playbook | valid for every project of this type; appears in `playbooks/<type>.md` | `approvers.playbook` in `brain.yaml` |
| company | a company rule; appears in `company/rules.md` | `approvers.company` |
| archived | no longer true; kept for history | any approver |

If no approvers or admins are configured, promotion is allowed and the tool says so.

## Capturing: when to propose a lesson

While working, propose `lesson add` when one of these happens (ask the person first, one line):

- the root cause of a bug was non-obvious and could happen elsewhere;
- a reviewer asked for the same change a second time;
- an approach saved hours, or a mistake cost hours;
- a client or a platform has a constraint that is not written anywhere;
- the person says "remember this", "next time…", "we always forget…".

```bash
python3 _system/scripts/brain.py lesson add "Rotate refresh tokens on every use" \
  --project ACME-PORTAL --skills oauth,python --tags auth \
  --do "Invalidate the used refresh token and issue a new one" \
  --why "A stolen refresh token otherwise stays valid for weeks" --evidence "PR #88"
```

Then fill **When** / **Do** / **Why** / **Example** in the file. One lesson, one idea; the **Do** line is what other agents will quote. The author is the person who found it, not whoever typed the command.

## Promoting

```bash
python3 _system/scripts/brain.py lesson list --scope candidate
python3 _system/scripts/brain.py lesson promote L-0007 --to playbook
```

Promotion regenerates the "approved lessons" block in the playbook or in `company/rules.md` (`digest` does it too). Review candidates in PM meetings or once a sprint; the dashboard lists those waiting. Never promote a lesson on your own initiative, and never your own work as "company" unless an approver asks.

## Surfacing: how practices reach the next person

- **Session start** in a project folder shows up to `context.practices` (5) items ranked: lessons of this project, then playbook lessons of its type, then company rules, with a bonus when the lesson's skills match the project `stack`. If there are few lessons, the starter checklist of the playbook fills the list.
- `lesson for --project CODE` gives the same list on demand; the MCP tool `lessons_for` gives it to other tools.
- When you start a task, mention the 2–3 practices that fit it, with the author: "Daniel's practice for this kind of auth work: rotate refresh tokens on every use (L-0001)". The colleague learns who to ask.

## Lessons are evidence of skills

Approved lessons add +0.5 per lesson to the author's skills that the lesson lists (projects worked on add +0.25 per stack technology; capped at +1 over the declared level). Staffing shows it as `python 4 (+0.5)`: what someone has shown, on top of what they declared.

## Keeping it healthy

- `health` flags candidates older than 30 days and lessons without author or scope.
- Archive lessons that stop being true (a framework changed, a client left) instead of deleting them.
- Playbook starter checklists are company data: edit them freely (admins), the generated block below stays intact.
