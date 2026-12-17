---
type: backend-api
owner:
updated: {{TODAY}}
---
# Playbook — Servizi backend e API

> Pratiche per ogni progetto di tipo backend-api. Contenuto iniziale: adattalo a come lavora {{COMPANY}}. Lo modificano admin e tech lead; il blocco «Lezioni approvate» è generato da `lessons/` con `brain.py digest`.

## Prima di iniziare

- Scrivere prima il contratto dell'API (OpenAPI/schema GraphQL) e condividerlo con chi lo usa.
- Concordare SLA, carico previsto e conservazione dei dati.

## Durante il lavoro

- Versionare l'API dal primo giorno; mai rompere i client esistenti in silenzio.
- Chiavi di idempotenza per le operazioni che creano o addebitano.
- Migrazioni del database nel repo, reversibili, eseguite dalla pipeline.
- Log strutturati con request id; nessun dato personale nei log.

## Qualità

- Contract test sullo schema; test di integrazione con un database vero in CI.
- Load test degli endpoint critici prima del rilascio.

## Consegna

- Endpoint di health e readiness; dashboard e alert su latenza e tasso di errore.
- Backup verificati con un ripristino, non solo perché esistono.

## Lezioni approvate (generato)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
