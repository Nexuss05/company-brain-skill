# {{COMPANY}} Brain — guida per il team

È il second brain dell'azienda: regole, clienti, progetti, persone e best practice in un posto solo, che ogni assistente AI (Claude, Codex, Cursor…) legge prima di aiutarti. Non devi ricordarti dove stanno le cose né aggiornare documenti a mano: racconti all'AI cosa è successo e lei tiene il brain aggiornato.

## Cosa puoi chiedere

- «A che punto siamo con ACME-PORTAL?» · «Cosa è in ritardo questa settimana?» · «Cosa devo fare oggi?»
- «Siamo passati in QA, restano due bug» · «Il cliente ha approvato i design» · «PRJ-142 mergiato»
- «Chi può entrare su ACME-PORTAL per 16 ore a settimana? Serve Kubernetes»
- «Giulia diventa PM di ACME-PORTAL»
- «Salvalo come lezione» · «Quali sono le nostre pratiche per le app mobile?»
- «Fammi vedere le mie ore di ieri» · «Aggiungi un'ora di sprint planning su ACME-142»

## La prima volta sul tuo computer

1. Clona il vault (o apri la cartella condivisa) e installa il plugin Company Brain nel tuo assistente AI.
2. Dalla cartella del vault esegui una volta: `python3 _system/scripts/brain.py setup --person tuo-id` (il tuo id è il nome della tua scheda in `people/`, per esempio `mario-rossi`). Se non hai una scheda, chiedi all'AI di crearla.
3. Apri le cartelle dei tuoi progetti come sempre: l'assistente riconosce il progetto e sa a che punto è.

## Come funzionano le ore

L'assistente annota quando lavori con lui, su quale progetto e quale ticket (dal nome del branch). Non salva mai quello che scrivi. Ogni giorno ricevi una bozza: la controlli, aggiungi riunioni o lavoro fatto senza assistente, confermi, e solo allora va sul sistema di ticketing. Dettagli: `_system/guides/worklog.md`.

## Regole per tutti

- Niente password, token o chiavi nel brain: si scrive dove sono custoditi.
- La tua scheda contiene solo informazioni professionali (ruolo, skill, disponibilità). Tieni le skill oneste e aggiornate.
- Non rinominare né cancellare progetti o persone: i progetti chiusi restano, con `phase: closed`.
- Regole aziendali, playbook e queste istruzioni li cambiano gli admin. Hai un'idea? Chiedi all'AI di salvarla come lezione: deciderà chi approva.

## Per gli admin

- Impostazioni: `brain.yaml` (admin, approvatori, tipi di progetto, sincronizzazione Git), `integrations/ticketing.yaml`, `company/phases.yaml`, `company/skills.yaml`.
- Le parti di sistema (`CLAUDE.md`, `AGENTS.md`, `INDEX.md`, questo file, `_system/`) si aggiornano dalla skill: `brain.py update`. I dati dell'azienda non vengono mai toccati.
- Ogni settimana: `brain.py health` (note vecchie o incoerenti), `brain.py lesson list --scope candidate` (lezioni da decidere), `brain.py dashboard`.
