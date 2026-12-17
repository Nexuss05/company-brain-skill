---
type: mobile-app
owner:
updated: {{TODAY}}
---
# Playbook — Mobile applications

> Practices for every mobile-app project. Starter content: adapt it to how {{COMPANY}} works. Admins and tech leads edit it; the block "Approved lessons" is generated from `lessons/` by `brain.py digest`.

## Before starting

- Agree platforms and minimum OS versions; native or cross-platform with an ADR.
- Request store accounts, certificates and bundle ids from the client in week one: they take days.
- Plan for store review time in the schedule (and possible rejections).

## During the work

- Offline and poor-network behaviour designed, not discovered.
- Secrets never in the app binary; tokens in the platform keychain/keystore.
- Analytics and crash reporting with the client's privacy policy in mind.

## Quality

- Test on real low-end devices, not only simulators.
- Accessibility: dynamic type, screen readers, contrast.

## Delivery

- Privacy labels/data-safety forms filled from what the app really collects.
- Staged rollout; watch crash-free rate before 100%.

## Approved lessons (generated)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
