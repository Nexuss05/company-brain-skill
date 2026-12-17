# Lessons and best practices

The brain gets better every week because what one person learns becomes a practice for everyone. A lesson travels through scopes:

| Scope | Applies to | Who promotes to it |
|---|---|---|
| `candidate` | Nobody yet: proposed | anyone (`brain.py lesson add`) |
| `project` | The project it came from | that project's PM, or a playbook/company approver |
| `playbook` | Every project of that type (`playbooks/<type>.md`) | `approvers.playbook` in `brain.yaml` (tech leads) |
| `company` | Every project (`company/rules.md`, generated block) | `approvers.company` (management) |
| `archived` | Nobody: wrong, obsolete or a duplicate | any approver |

## When to propose one

Propose it, don't wait to be asked, when:

- a bug had a non-obvious root cause that could happen elsewhere;
- a code review comment is the kind that comes back on every project;
- the same correction was asked twice in the same session or by the same client;
- a setup, deployment or integration trick saved hours;
- an estimate was badly off and the reason is reusable.

Ask "Shall I save this as a lesson?" in one line. If yes:

```bash
python3 _system/scripts/brain.py lesson add "Short imperative title" --project CODE --tags auth,oauth --skills oauth,python --evidence "PR #88"
```

Then fill the body of the created file: **When** (situation), **Do** (the practice), **Why** (what goes wrong otherwise), **Example** (link or short snippet). Keep it under 15 lines. No client secrets, no blame.

## Promoting

```bash
python3 _system/scripts/brain.py lesson list --scope candidate
python3 _system/scripts/brain.py lesson promote L-0007 --to playbook [--by person-id]
python3 _system/scripts/brain.py lesson promote L-0007 --to archived
```

The script checks that the person (`--by`, default: the person of this machine) can approve that scope, records `approved_by` and the date, and regenerates the "Approved lessons" block of the playbooks and of `company/rules.md` (`brain.py digest` does the same). Approved lessons are also evidence for the author's skills in `people/_roster.md`.

## How lessons reach people

At session start, the hook shows the top practices for the project of the current folder: company rules, then the playbook of the project type, then the project's own lessons, matched against the project stack. When you start a task, mention the two or three that fit, with the author's name, so people know whom to ask.
