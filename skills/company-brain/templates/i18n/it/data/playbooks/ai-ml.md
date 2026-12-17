---
type: ai-ml
owner:
updated: {{TODAY}}
---
# Playbook — Progetti di AI e machine learning

> Pratiche per ogni progetto di tipo ai-ml. Contenuto iniziale: adattalo a come lavora {{COMPANY}}. Lo modificano admin e tech lead; il blocco «Lezioni approvate» è generato da `lessons/` con `brain.py digest`.

## Prima di iniziare

- Definire la metrica di successo e un set di valutazione prima di scegliere il modello.
- Chiarire con il cliente quali dati possono andare a quale fornitore di modelli (contratto, regione, conservazione).
- Stimare presto il costo per richiesta e al mese; concordare un tetto di spesa.

## Durante il lavoro

- Versionare prompt, dataset e modelli come il codice.
- Valutazione automatica in CI sul set di valutazione: nessuna modifica ai prompt va in produzione senza.
- Guardrail: validazione dell'input, controlli sull'output, revisione umana dove gli errori costano.
- Loggare input e output solo come consentito dall'accordo sui dati.

## Qualità

- Red teaming per prompt injection, fuga di dati e output dannosi.
- Monitorare latenza, costi e deriva della qualità dopo il rilascio.

## Consegna

- Fallback quando il modello o il fornitore non risponde.
- Documentare per il cliente modello, versione e limiti noti.

## Lezioni approvate (generato)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
