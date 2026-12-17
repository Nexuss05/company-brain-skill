---
type: data-pipeline
owner:
updated: {{TODAY}}
---
# Playbook — Data pipelines and analytics

> Practices for every data-pipeline project. Starter content: adapt it to how {{COMPANY}} works. Admins and tech leads edit it; the block "Approved lessons" is generated from `lessons/` by `brain.py digest`.

## Before starting

- Map sources, owners, volumes, freshness required and personal data involved.
- Agree the data model and naming conventions with the consumers.

## During the work

- Pipelines idempotent and re-runnable for any date range.
- Schema checks and data-quality tests (nulls, ranges, uniqueness) at every stage.
- Infrastructure and orchestration as code (Terraform, Airflow/dbt in Git).

## Quality

- Reconcile counts and totals with the source system.
- Alert on late or failed runs and on quality-test failures.

## Delivery

- Data catalogue/lineage updated.
- Access to personal data limited and logged.

## Approved lessons (generated)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
