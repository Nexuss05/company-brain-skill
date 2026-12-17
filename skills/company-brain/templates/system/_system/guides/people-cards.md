# People cards

One file per employee: `people/<id>.md`, created with `brain.py new-person "Full Name" --role "…" --areas …`. The id is the name in lowercase with hyphens (`mario-rossi`).

## What goes in (front matter)

| Key | Meaning |
|---|---|
| `name`, `role`, `seniority` | Display name, job title, `junior` · `mid` · `senior` · `lead` |
| `areas` | Main areas from `company/skills.yaml` (`ai-ml`, `devops`, `security`, `fullstack`, `frontend`, `backend`, `mobile`, `data`, `qa`, `pm`, `design`) |
| `skills` | `{skill: level}` with levels 1 basic · 2 working · 3 autonomous · 4 expert · 5 company reference. Skill names from `company/skills.yaml` when possible, lowercase |
| `capacity_h_week` | Contract hours per week |
| `other_load_pct` | Share of the week on internal duties (sales support, mentoring, internal tools) |
| `unavailable` | `- {from: date, until: date}`: leave or other absence. No reason needed, never health information |
| `can_pm` | `true` if the person can be PM of a project |
| `ticketing_user`, `git_user` | Accounts, so worklogs and commits map to the person |
| `languages`, `location` | Working languages, city or "remote" (useful for client meetings) |
| `active` | `false` when the person leaves (the card stays for history) |

Allocation is **not** in the card: it comes from `team` in the projects' `STATUS.md`, so it never goes out of sync.

## The body

Free text the person owns: what they like to work on, what they want to learn, certifications, notable projects. Keep it professional and short.

## Never in a card

Salary, bank details, home address, personal phone, health, family, government ids, performance reviews or judgements. The vault is readable by the whole company.

## Who updates it

The person, or their lead with them. When evidence suggests a skill changed (approved lessons, projects), propose the update; don't change levels silently.
