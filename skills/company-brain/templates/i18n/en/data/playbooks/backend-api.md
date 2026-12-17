---
type: backend-api
owner:
updated: {{TODAY}}
---
# Playbook — Backend services and APIs

> Practices for every backend-api project. Starter content: adapt it to how {{COMPANY}} works. Admins and tech leads edit it; the block "Approved lessons" is generated from `lessons/` by `brain.py digest`.

## Before starting

- Write the API contract first (OpenAPI/GraphQL schema) and share it with consumers.
- Agree SLAs, expected load and data retention.

## During the work

- Version the API from day one; never break existing clients silently.
- Idempotency keys for operations that create or charge.
- Database migrations in the repo, reversible, run by the pipeline.
- Structured logs with a request id; no personal data in logs.

## Quality

- Contract tests against the schema; integration tests with a real database in CI.
- Load test the critical endpoints before release.

## Delivery

- Health and readiness endpoints; dashboards and alerts on latency and error rate.
- Backups tested by restoring, not only by existing.

## Approved lessons (generated)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
