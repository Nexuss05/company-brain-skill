---
type: mobile-app
owner:
updated: {{TODAY}}
---
# Playbook — Applicazioni mobile

> Pratiche per ogni progetto di tipo mobile-app. Contenuto iniziale: adattalo a come lavora {{COMPANY}}. Lo modificano admin e tech lead; il blocco «Lezioni approvate» è generato da `lessons/` con `brain.py digest`.

## Prima di iniziare

- Concordare piattaforme e versioni minime del sistema; nativo o cross-platform con un ADR.
- Chiedere al cliente account degli store, certificati e bundle id nella prima settimana: servono giorni.
- Mettere in calendario i tempi di revisione degli store (e i possibili rifiuti).

## Durante il lavoro

- Comportamento offline e con rete scarsa progettato, non scoperto.
- Mai segreti nel binario dell'app; token nel keychain/keystore della piattaforma.
- Analytics e crash reporting coerenti con la privacy policy del cliente.

## Qualità

- Test su dispositivi reali di fascia bassa, non solo simulatori.
- Accessibilità: testo dinamico, screen reader, contrasto.

## Consegna

- Etichette privacy / data safety compilate da ciò che l'app raccoglie davvero.
- Rilascio graduale; controllare il crash-free rate prima del 100%.

## Lezioni approvate (generato)

<!-- brain:lessons:start -->
<!-- brain:lessons:end -->
