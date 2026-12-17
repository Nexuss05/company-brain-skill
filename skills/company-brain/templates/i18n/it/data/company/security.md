---
updated: {{TODAY}}
---
# Sicurezza e trattamento dei dati

> Regole minime. Se il contratto del cliente è più severo, vale il contratto. Solo admin.

- **Segreti:** solo nel secret manager aziendale (TBD) o nei segreti della CI. Si ruotano al primo sospetto e quando qualcuno lascia.
- **Accessi:** privilegi minimi, account personali, MFA ovunque. Accessi tolti l'ultimo giorno di progetto o di lavoro.
- **Dati dei clienti:** mai copiati su dispositivi personali; dati di produzione per i test solo anonimizzati e con consenso.
- **Strumenti AI:** niente codice o dati riservati del cliente in strumenti AI che il cliente non ha approvato. Questo brain non contiene segreti né dati personali oltre alle schede professionali.
- **Dipendenze:** scansione automatica delle vulnerabilità; i problemi critici si correggono prima del rilascio.
- **Incidenti:** si segnalano subito a TBD; non si nascondono né si correggono in silenzio. Le violazioni di dati personali hanno scadenze di legge (GDPR: 72 ore per l'autorità).
- **Dispositivi:** disco cifrato, blocco schermo, aggiornamenti del sistema.
