---
type: devops-platform
owner:
updated: {{TODAY}}
---
# Playbook — DevOps, cloud and platform projects

> Practices for every devops-platform project. Starter content: adapt it to how {{COMPANY}} works. Admins and tech leads edit it; the block "Approved lessons" is generated from `lessons/` by `brain.py digest`.

## Before starting

- Inventory what exists; agree RPO/RTO, budget and compliance constraints.
- Landing zone, accounts and network design with an ADR.

## During the work

- Everything as code (Terraform/Pulumi, Helm, pipelines); no manual changes in consoles.
- Separate environments and credentials; least-privilege roles.
- Cost tags on every resource; budget alerts.

## Quality

- Plan/diff reviewed in pull requests before apply.
- Disaster-recovery drill before go-live.

## Delivery

- Runbooks for on-call: alerts, dashboards, how to roll back.
- Handover of ownership and access to the client documented.

## Approved lessons (generated)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
