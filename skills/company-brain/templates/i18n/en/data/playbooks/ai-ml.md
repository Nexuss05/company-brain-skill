---
type: ai-ml
owner:
updated: {{TODAY}}
---
# Playbook — AI and machine learning projects

> Practices for every ai-ml project. Starter content: adapt it to how {{COMPANY}} works. Admins and tech leads edit it; the block "Approved lessons" is generated from `lessons/` by `brain.py digest`.

## Before starting

- Define the success metric and an evaluation set before choosing a model.
- Clarify with the client which data may be sent to which model provider (contract, region, retention).
- Estimate cost per request and per month early; agree a budget ceiling.

## During the work

- Version prompts, datasets and models like code.
- Automatic evaluation in CI on the evaluation set; no prompt change ships without it.
- Guardrails: input validation, output checks, human review where errors are costly.
- Log inputs and outputs only as allowed by the data agreement.

## Quality

- Red-team for prompt injection, data leakage and harmful outputs.
- Track latency, cost and quality drift after release.

## Delivery

- Fallback when the model or provider is down.
- Document model, version and known limits for the client.

## Approved lessons (generated)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
