---
code: {{CODE}}
name: "{{NAME}}"
client: {{CLIENT}}
type: {{TYPE}}
phase: {{PHASE}}
health: green
pm: {{PM}}
pm_history:
  - {person: {{PM}}, from: {{TODAY}}}
team: []
stack: []
repos: []
ticketing: {project_key: "", board: "", default_issue: ""}
start: {{TODAY}}
target_date:
milestones: []
summary: "Progetto creato, perimetro da definire."
next_step: "Compila team, repo e chiave del ticketing, poi definisci la prima milestone."
blockers: []
budget_hours:
updated: {{TODAY}}
---
# {{NAME}}

> A che punto è il progetto adesso. Il front matter è la verità (lo leggono script, dashboard e AI): questa pagina resta allineata. Basta dire all'AI cosa è successo.

## Adesso

**Fase:** {{PHASE}} · **Salute:** green · **PM:** [[{{PM}}]]
**In sintesi:** progetto creato, perimetro da definire.
**Prossimo passo:** compila team, repo e chiave del ticketing, poi definisci la prima milestone.

## Prossimi passi

| Cosa | Chi | Entro |
|---|---|---|
| Definire perimetro e prima milestone | [[{{PM}}]] | |

## Milestone

| Milestone | Scadenza | Stato |
|---|---|---|

## Rischi e blocchi

- Nessuno

## Decisioni chiave

- (ADR in `decisions/`)

## Dove trovare le cose

- Cliente: [[{{CLIENT}}]]
- Repo:
- Ambienti (solo URL, mai credenziali):
- Board / ticket:
- Documenti e design:
- Registro: [[LOG]]
