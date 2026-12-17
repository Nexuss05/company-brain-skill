# Staffing: who can join, who is free, who knows it

The brain suggests people for work with a **transparent score**: every number comes with the reason behind it, so a PM can disagree with it in a second. It suggests; people decide.

## Questions it answers

```bash
python3 _system/scripts/brain.py staffing suggest --skills kubernetes:3,terraform:2 [--hours 16] [--project CODE] [--on 2027-01-10]
python3 _system/scripts/brain.py staffing load [--on 2027-01-10]
python3 _system/scripts/brain.py staffing who-knows llm [--min-level 3]
```

- `--skills`: required skills with the minimum useful level (1–5). Use the names of `company/skills.yaml` and people cards; if the user says "someone for the AI part", translate it to concrete skills and say which ones you used.
- `--hours`: hours per week the work needs (default: half a person's capacity).
- `--project`: the target project, for experience (same project, same client, same type).
- `--on`: the date to evaluate availability and allocations (leaves, team entries with `from`/`to`).
- `--extra-load person=hours`: open work from the ticketing system not yet reflected in the vault (see below).
- `--all`: also people below half the required skills.

## The score

`score = 0.5 × skills + 0.3 × availability + 0.2 × experience` (weights in `brain.yaml → staffing.weights`).

- **Skills** (0–1): for each required skill, the person's effective level ÷ required level (capped, a bit of headroom above the requirement counts), averaged. A missing skill halves the score. Effective level = declared level + evidence: approved lessons that list the skill (+0.5 each), past projects whose `stack` includes it (+0.25 each), capped at +1. Without a declared level, evidence alone gives at most 2.
- **Availability** (0–1): free hours per week ÷ hours needed. Free hours = capacity × (100% − effective load). Unavailable on the date = 0.
- **Experience** (0–1): 1 if they work or worked on this project; 0.6 if they worked for the same client; up to 0.8 for projects of the same type.

## Load

Effective load = max(declared, measured) + extra load.

- **Declared**: sum of `pct` in the `team` entries of active projects on that date (STATUS.md), plus `other_load_pct` of the card.
- **Measured**: confirmed worklog hours per week over the last `window_days` (14), as % of `capacity_h_week`.
- Taking the max avoids both blind spots: a person allocated 50% who is in fact working full time on it, and a person working on things nobody wrote in a team list.
- Over 100% is flagged as overloaded.

## Using the ticketing system

When the ticketing system is connected, enrich the picture before suggesting:

1. For each candidate (top 5–8), list their open assigned issues (`list_assigned`; Jira: `assignee = <account> AND statusCategory != Done`).
2. Turn remaining estimates (or story points with the team's conversion, or a count × typical size if there are no estimates) into hours per week over the coming two weeks.
3. Run `staffing suggest ... --extra-load mario-rossi=12 --extra-load anna-verdi=4` and say which numbers came from the ticketing system.
4. Issue history also shows experience: who closed issues in the same project or component recently.

## Presenting the result

Give the top 3–5 as a short table: name, score, the reasons line, and one sentence of judgement ("strongest on Terraform but fully booked until February; Anna is a good second with 20 h free"). Mention trade-offs the numbers don't see when you know them (time zones, a seniority mix the project needs, someone already PM on two projects). Then stop: assigning is a decision for the PM or management. If they decide, update the project `team` (person, role, pct, from) and run `digest`.

## What it never does

- Rank people by hours logged, speed, tickets closed or any productivity measure.
- Use data outside the vault and the ticketing system (chats, calendars, HR systems) unless the company configured it.
- Change allocations or assign people on its own.
