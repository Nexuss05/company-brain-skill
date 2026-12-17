# PM handover

PMs rotate: a project can change PM several times. The handover makes the new PM operational in minutes.

```bash
python3 _system/scripts/brain.py handover CODE --to new-pm-id [--date YYYY-MM-DD]
```

The script:

1. closes the current PM in `pm_history` (`to:` the day before), adds the new one, sets `pm`;
2. creates `projects/<CODE>/HANDOVER-YYYY-MM-DD.md` from the template, already filled with: summary, phase, health, next step, blockers, milestones, team, open decisions (ADRs `proposed`), the last 15 log lines and confirmed hours vs budget;
3. writes a log line and regenerates the digests.

Then **you complete the sections marked for the AI**, from `STATUS.md`, the log, the decisions and what the outgoing PM tells you:

- **Risks and open issues** (with owner);
- **Client relationship**: contacts, how they like to work, sensitive topics (professional facts only);
- **What the new PM must do in the first week**;
- **Where things are**: environments, documents, boards, recurring meetings.

Ask the outgoing PM for anything not written. Mark what you could not verify as `TBD`. The handover note is never rewritten later: the next handover creates a new one.
