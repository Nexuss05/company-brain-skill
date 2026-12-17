---
updated: {{TODAY}}
---
# Engineering standards

> Defaults for every project; a project can deviate with an ADR. Admins only.

## Git

- Trunk-based or GitFlow: TBD. Default: short-lived branches from `main`, merged by pull request.
- Branch names: `feature/KEY-123-short-title`, `fix/KEY-123-…`, `chore/…`.
- Commits: Conventional Commits (`feat:`, `fix:`, `chore:`…), ticket key in the body or the branch.
- `main` is protected: no direct pushes, at least one approval, CI green.

## Pull requests

- Small (aim for < 400 lines changed), one purpose, description with what/why/how to test.
- The author resolves comments; the reviewer approves. Review within one working day.

## Definition of Done

- [ ] Acceptance criteria met and demoed
- [ ] Tests written or updated; CI green
- [ ] Code reviewed and merged
- [ ] Docs/README/ADR updated where needed
- [ ] Deployed to the agreed environment
- [ ] Ticket updated, hours logged

## Code

- Formatter and linter configured in the repo and enforced in CI.
- Configuration through environment variables; `.env.example` committed, `.env` never.
- Dependencies pinned; vulnerability scan in CI.

## Environments

- At least `dev`, `staging`, `production`. Staging mirrors production. Nobody deploys to production by hand outside the documented pipeline.
