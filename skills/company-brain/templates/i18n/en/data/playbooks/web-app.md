---
type: web-app
owner:
updated: {{TODAY}}
---
# Playbook — Web applications

> Practices for every web-app project. Starter content: adapt it to how {{COMPANY}} works. Admins and tech leads edit it; the block "Approved lessons" is generated from `lessons/` by `brain.py digest`.

## Before starting

- Agree browsers, devices and accessibility level (WCAG 2.2 AA by default) in writing.
- Choose rendering (SPA, SSR, static) with an ADR: it drives SEO, hosting and cost.
- Set up environments and the CI pipeline in the first sprint, not the last.

## During the work

- Design tokens and a component library before the first screens multiply.
- Validate on the server too; never trust client-side checks.
- Feature flags for anything that might not be ready on release day.

## Quality

- End-to-end tests (Playwright or Cypress) on the critical paths: sign-up, login, payment, main flow.
- Lighthouse budget in CI (performance, accessibility).
- Security headers, CSRF protection, dependency scan.

## Delivery

- Rollback plan written before go-live.
- Error tracking and uptime monitoring active from the first deploy.

## Approved lessons (generated)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
