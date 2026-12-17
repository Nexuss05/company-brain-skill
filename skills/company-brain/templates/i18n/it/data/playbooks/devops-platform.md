---
type: devops-platform
owner:
updated: {{TODAY}}
---
# Playbook — Progetti DevOps, cloud e piattaforma

> Pratiche per ogni progetto di tipo devops-platform. Contenuto iniziale: adattalo a come lavora {{COMPANY}}. Lo modificano admin e tech lead; il blocco «Lezioni approvate» è generato da `lessons/` con `brain.py digest`.

## Prima di iniziare

- Inventario dell'esistente; concordare RPO/RTO, budget e vincoli di conformità.
- Landing zone, account e rete progettati con un ADR.

## Durante il lavoro

- Tutto come codice (Terraform/Pulumi, Helm, pipeline); nessuna modifica manuale nelle console.
- Ambienti e credenziali separati; ruoli con privilegi minimi.
- Tag di costo su ogni risorsa; alert sul budget.

## Qualità

- Plan/diff rivisti nelle pull request prima dell'apply.
- Prova di disaster recovery prima del go-live.

## Consegna

- Runbook per la reperibilità: alert, dashboard, come tornare indietro.
- Passaggio di proprietà e accessi al cliente documentato.

## Lezioni approvate (generato)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
