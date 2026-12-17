---
updated: {{TODAY}}
---
# Standard di sviluppo

> Valori di base per ogni progetto; un progetto può discostarsene con un ADR. Solo admin.

## Git

- Trunk-based o GitFlow: TBD. Di base: branch brevi da `main`, uniti con pull request.
- Nomi dei branch: `feature/KEY-123-titolo-breve`, `fix/KEY-123-…`, `chore/…`.
- Commit: Conventional Commits (`feat:`, `fix:`, `chore:`…), chiave del ticket nel corpo o nel branch.
- `main` protetto: niente push diretti, almeno un'approvazione, CI verde.

## Pull request

- Piccole (meglio sotto le 400 righe cambiate), un solo scopo, descrizione con cosa/perché/come provarla.
- L'autore risolve i commenti; il revisore approva. Revisione entro un giorno lavorativo.

## Definition of Done

- [ ] Criteri di accettazione soddisfatti e mostrati
- [ ] Test scritti o aggiornati; CI verde
- [ ] Codice rivisto e unito
- [ ] Documentazione/README/ADR aggiornati dove serve
- [ ] Rilasciato nell'ambiente concordato
- [ ] Ticket aggiornato, ore registrate

## Codice

- Formatter e linter configurati nel repo e controllati in CI.
- Configurazione con variabili d'ambiente; `.env.example` nel repo, `.env` mai.
- Dipendenze bloccate; scansione delle vulnerabilità in CI.

## Ambienti

- Almeno `dev`, `staging`, `production`. Staging come produzione. Nessuno rilascia in produzione a mano fuori dalla pipeline documentata.
