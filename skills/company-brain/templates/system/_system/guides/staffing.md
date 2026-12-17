# Staffing and workload

## Where the data comes from

| Data | Source |
|---|---|
| Skills and levels (1–5) | `skills` in `people/<id>.md`, declared by the person and reviewed by their lead |
| Evidence | Approved lessons by the person (`skills` field of the lesson), past projects of the same type or client |
| Allocation | `team` in each project's `STATUS.md` (`pct` of the week, `from`/`until`) + `other_load_pct` of the person (internal duties) |
| Real load | Confirmed worklog of the last `staffing.window_days` days |
| Availability | `capacity_h_week` and `unavailable` periods of the person |
| Open tickets | Not in the vault: ask the ticketing system (`list_assigned`) and pass them with `--extra-load person=hours` if relevant |

## Commands

```bash
python3 _system/scripts/brain.py staffing load                       # everyone, lightest first
python3 _system/scripts/brain.py staffing suggest --skills kubernetes:3,terraform:2 --hours 16 [--project CODE] [--on 2027-01-10]
python3 _system/scripts/brain.py staffing who-knows llm
```

`suggest` ranks people with a transparent score: skills (match against required levels, plus evidence), availability (free hours against the hours needed), experience (same client, same project type, same project). The weights are in `brain.yaml` › `staffing.weights`. Every row says why.

## Rules

- You suggest; the PM or management decides. After a decision, update `team` in `STATUS.md` and run `brain.py digest`.
- Explain the ranking in plain words: "Anna: Kubernetes 4, Terraform 3, 20 free hours a week, worked on two platform projects".
- Never rank or judge people by productivity, speed or hours worked. Hours only measure availability.
- A skill level the person has not declared is `TBD`, not a guess. If the evidence suggests a higher level, propose updating the card to the person and their lead.
- Someone loaded over 100% is a problem to flag, not a resource to use.
