---
type: data-pipeline
owner:
updated: {{TODAY}}
---
# Playbook — Pipeline di dati e analytics

> Pratiche per ogni progetto di tipo data-pipeline. Contenuto iniziale: adattalo a come lavora {{COMPANY}}. Lo modificano admin e tech lead; il blocco «Lezioni approvate» è generato da `lessons/` con `brain.py digest`.

## Prima di iniziare

- Mappare fonti, responsabili, volumi, freschezza richiesta e dati personali coinvolti.
- Concordare modello dati e convenzioni di nomi con chi li userà.

## Durante il lavoro

- Pipeline idempotenti e rilanciabili su qualsiasi intervallo di date.
- Controlli di schema e test di qualità (null, intervalli, unicità) a ogni passaggio.
- Infrastruttura e orchestrazione come codice (Terraform, Airflow/dbt in Git).

## Qualità

- Riconciliare conteggi e totali con il sistema sorgente.
- Alert su esecuzioni in ritardo o fallite e su test di qualità non superati.

## Consegna

- Catalogo dati / lineage aggiornato.
- Accesso ai dati personali limitato e tracciato.

## Lezioni approvate (generato)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
