---
type: web-app
owner:
updated: {{TODAY}}
---
# Playbook — Applicazioni web

> Pratiche per ogni progetto di tipo web-app. Contenuto iniziale: adattalo a come lavora {{COMPANY}}. Lo modificano admin e tech lead; il blocco «Lezioni approvate» è generato da `lessons/` con `brain.py digest`.

## Prima di iniziare

- Concordare per iscritto browser, dispositivi e livello di accessibilità (di base WCAG 2.2 AA).
- Scegliere il rendering (SPA, SSR, statico) con un ADR: decide SEO, hosting e costi.
- Ambienti e pipeline CI nel primo sprint, non nell'ultimo.

## Durante il lavoro

- Design token e libreria di componenti prima che le schermate si moltiplichino.
- Validare anche lato server: i controlli lato client non bastano mai.
- Feature flag per tutto quello che potrebbe non essere pronto il giorno del rilascio.

## Qualità

- Test end-to-end (Playwright o Cypress) sui percorsi critici: registrazione, login, pagamento, flusso principale.
- Budget Lighthouse in CI (prestazioni, accessibilità).
- Security header, protezione CSRF, scansione delle dipendenze.

## Consegna

- Piano di rollback scritto prima del go-live.
- Error tracking e monitoraggio dell'uptime attivi dal primo deploy.

## Lezioni approvate (generato)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
