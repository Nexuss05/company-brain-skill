# Phases

The phase list and the gate of each phase live in `company/phases.yaml`; admins can change them. Default:

| Phase | What happens | Gate to leave it |
|---|---|---|
| `discovery` | Understand the client's problem, goals, constraints, budget | Scope and goals agreed; go/no-go |
| `analysis` | Requirements, user stories, estimates, risks | Backlog with estimates accepted; contract or SOW signed |
| `design` | Architecture, UX/UI, technical choices (ADRs) | Architecture and key designs approved |
| `development` | Build, in sprints or continuous flow | Scope of the release complete, code reviewed, CI green |
| `qa` | Internal testing: functional, regression, performance, security | No open blocker or critical bug |
| `uat` | The client tests in a staging environment | Client sign-off |
| `release` | Go-live, migration, monitoring, hypercare | Stable in production; handover to support done |
| `maintenance` | Support, fixes, small evolutions under contract | Contract ends |
| `closed` | Finished. The vault keeps everything | — |
| `on-hold` | Paused (any time). Write why and until when in `summary` | — |

Rules:

- A project has one `phase`. Parallel streams (a release in QA while the next is in development) go in `milestones`; the project phase is the one of the most advanced open stream.
- Moving forward with the gate not met: say what is missing, ask for confirmation, and record the choice in the log ("moved to QA with known issue X, approved by <person>").
- Moving backward (UAT finds a blocker → development) is normal: log the reason.
- Every phase change: `STATUS.md`, a log line, `brain.py digest`. If the ticketing system has a matching board or version, mention it but don't change it unless asked.
