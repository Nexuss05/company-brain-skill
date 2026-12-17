<p align="center">
  <img src="assets/banner.it.png" alt="Company Brain, una skill per agenti AI che dà a una software house un unico secondo cervello condiviso: progetti, persone, competenze, pratiche e ore" width="100%">
</p>

<p align="center">
  <a href="README.md"><img alt="English" src="https://img.shields.io/badge/English-555?style=for-the-badge"></a>
  <img alt="Italiano" src="https://img.shields.io/badge/Italiano-7c48ff?style=for-the-badge">
</p>

<p align="center">
  <a href="LICENSE"><img alt="Licenza: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Skill per Claude Code" src="https://img.shields.io/badge/Claude%20Code-skill%20%2B%20plugin-8A5CFF">
  <img alt="Ticketing" src="https://img.shields.io/badge/ticketing-Jira%20%7C%20Linear%20%7C%20GitHub%20%7C%20GitLab%20%7C%20Azure%20DevOps%20%7C%20YouTrack%20%7C%20custom-black">
  <img alt="Python, solo libreria standard" src="https://img.shields.io/badge/python-3.8%2B%20stdlib%20only-3776AB">
  <img alt="macOS, Windows, Linux" src="https://img.shields.io/badge/runs%20on-macOS%20%7C%20Windows%20%7C%20Linux-555">
  <a href="https://github.com/Nexuss05/company-brain-skill/actions/workflows/test.yml"><img alt="Test" src="https://github.com/Nexuss05/company-brain-skill/actions/workflows/test.yml/badge.svg"></a>
</p>

# Company Brain: il secondo cervello condiviso per software house (Claude Code, Codex, Cursor, Copilot…)

**Una [Agent Skill](https://agentskills.io) e un plugin per Claude Code che costruiscono e mantengono un unico cervello condiviso per una software house piccola o media: regole aziendali, clienti, progetti e le loro fasi, schede dei dipendenti con le competenze, cambi di PM, best practice imparate dai colleghi e ore lavorate. Tutto in un repository Git di note Markdown collegato al vostro sistema di ticketing.**

Ogni agente AI che lo apre conosce l'intera azienda in poche centinaia di token: chi lavora su cosa, a che punto è ogni progetto, chi conosce Kubernetes e ha tempo la settimana prossima, cosa ha imparato il team l'ultima volta che ha costruito qualcosa di simile. Mentre le persone lavorano, l'agente lo tiene aggiornato e trasforma le sessioni AI in ore che ognuno conferma prima che arrivino su Jira (o sul sistema che usate).

Ogni azienda crea il proprio brain a partire dalla skill. La skill è generica; il vault è vostro.

| Il brain conosce | E si collega a |
|---|---|
| Regole aziendali, standard di sviluppo e sicurezza, onboarding | **Jira** (MCP Atlassian Rovo o REST) |
| Clienti e i loro progetti | **Linear**, **GitHub Issues**, **GitLab** |
| Fasi di progetto: discovery → design → sviluppo → QA → UAT → rilascio → manutenzione | **Azure DevOps**, **YouTrack** |
| Schede dei dipendenti: ruolo, seniority, competenze da 1 a 5, capacità, ferie | **Il vostro ticketing interno** (un contratto di 7 operazioni) |
| PM di ogni progetto, con storico e note di passaggio di consegne | **Hosting Git**: Bitbucket, GitHub, GitLab, oppure un NAS |
| Best practice per tipo di progetto, con chi le ha trovate | **Google Cloud Run** per un server MCP centrale in sola lettura |
| Ore confermate per persona, progetto e ticket | **Obsidian** per sfogliare le note |

## Cosa fa

- **Avvio in una sola sessione:**
  - chiede nome dell'azienda, lingua delle note (italiano o inglese), sistema di ticketing e come raggiungerlo, dove tenere il vault;
  - crea il vault: regole, fasi, tassonomia delle competenze, playbook per tipo di progetto, istruzioni per l'AI;
  - importa persone, clienti e progetti da CSV o dal sistema di ticketing.
- **Contesto con pochissimi token:**
  - una sessione che parte nella cartella di un progetto riceve chi sta lavorando, il progetto di quella cartella (fase, stato, PM, prossimo passo, blocchi), il ticket dal branch Git e le pratiche del team che c'entrano;
  - i riepiloghi generati (`_portfolio.md`, `_roster.md`, matrice delle competenze) danno l'intera azienda in una lettura;
  - `INDEX.md` dice all'agente quale file risponde a ogni tipo di domanda.
- **Progetti sempre aggiornati:** stato nel front matter YAML (la verità per le macchine), un log con una riga per evento, decisioni come ADR, fasi con i criteri per chiuderle, avvisi sugli stati vecchi.
- **Suggerimenti di staffing motivati:**
  - "chi può entrare in questo progetto?" ordina le persone per competenze (livello dichiarato più le prove dal lavoro svolto), disponibilità (allocazione dichiarata contro ore confermate, ferie) ed esperienza (stesso progetto, cliente o tipo);
  - si possono aggiungere al carico i ticket aperti nel sistema di ticketing;
  - suggerisce, decidono le persone. Non classifica mai nessuno per produttività.
- **Cambi di PM:** storico dei PM per progetto e una nota di passaggio di consegne precompilata (fotografia del progetto, decisioni aperte, log recente) che l'agente completa con rischi e priorità della prima settimana.
- **Best practice che passano di mano:** la lezione trovata da uno sviluppatore viene registrata con il suo autore, promossa da un tech lead nel playbook di quel tipo di progetto e mostrata al prossimo collega che inizia un lavoro simile, con il merito a chi l'ha trovata.
- **Ore senza timesheet:**
  - le sessioni AI (Claude Code, Codex) diventano una bozza giornaliera per persona: tempo, progetto dalla cartella, ticket dal branch. Il testo delle conversazioni non viene mai salvato;
  - la persona la corregge e la conferma; nel vault vanno solo le ore confermate;
  - invio ai worklog di Jira, a `/spend` di GitLab, ai work item di YouTrack, ai commenti di GitHub e Linear, ai campi di Azure DevOps o a un vostro endpoint.
- **Controllo dello stato** per stati vecchi, PM mancanti, persone sovraccariche, milestone scadute, lezioni candidate da troppo tempo, segreti e dati sensibili nelle note.
- **Dashboard:** una pagina HTML con portfolio per fase, carico del team, ore rispetto al budget, lezioni in attesa e controllo dello stato.
- **Server MCP centrale in sola lettura** per persone e strumenti che non hanno il vault, installabile su Cloud Run.
- **Governance:** file protetti riservati agli admin (bloccati da un hook e da `CODEOWNERS`), sincronizzazione Git a inizio e fine sessione, niente segreti né dati personali sensibili nel vault.

### Come funziona

<p align="center">
  <img src="assets/how-it-works.it.png" alt="Come funziona Company Brain: il vault in Git contiene azienda, clienti, progetti, persone, playbook, lezioni e ore; gli hook degli agenti danno il contesto a inizio sessione e raccolgono le ore; le ore confermate vanno al sistema di ticketing; un server MCP in sola lettura e una dashboard servono chi non ha il vault" width="100%">
</p>

### La dashboard

<p align="center">
  <img src="assets/dashboard.it.png" alt="Dashboard di Company Brain in tema scuro: riquadri di sintesi, progetti attivi per fase con stato e prossimo passo, carico del team rispetto alla capacità (dati di esempio di un'azienda fittizia)" width="100%">
</p>

## Installazione

<p align="center"><img src="assets/install.it.png" alt="Installare la skill in Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, Windsurf o come file unico" width="100%"></p>

### Opzione A: come plugin di Claude Code (consigliata)

Il plugin aggiunge gli hook: contesto a inizio sessione, raccolta delle ore, sincronizzazione Git, protezione dei file aziendali.

In Claude Code:
```
/plugin marketplace add Nexuss05/company-brain-skill
/plugin install company-brain@company-brain-skill
```
Oppure da terminale:
```bash
claude plugin marketplace add Nexuss05/company-brain-skill
claude plugin install company-brain@company-brain-skill
```
Gli aggiornamenti arrivano con `/plugin marketplace update`. Gli hook non fanno nulla finché non lanciate `setup` su quel computer, quindi installarlo non ha rischi.

### Opzione B: copiare la cartella della skill

macOS e Linux:
```bash
git clone https://github.com/Nexuss05/company-brain-skill.git
mkdir -p ~/.claude/skills
cp -R company-brain-skill/skills/company-brain ~/.claude/skills/
```
Windows (PowerShell):
```powershell
git clone https://github.com/Nexuss05/company-brain-skill.git
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse company-brain-skill\skills\company-brain "$HOME\.claude\skills\"
```
Senza plugin non ci sono hook: l'agente segue il `CLAUDE.md` del vault e a fine giornata lanciate `brain.py worklog collect`.

### Opzione C: Claude.ai (web e app desktop)

1. Scaricate `company-brain.zip` dall'[ultima release](https://github.com/Nexuss05/company-brain-skill/releases/latest). Contiene la cartella `company-brain/` con `SKILL.md`, `references/`, `templates/` e `scripts/`.
2. In Claude aprite le impostazioni delle Skill (Personalizza → Skill), scegliete **Carica una skill** e selezionate lo zip. L'esecuzione del codice deve essere attiva.

Lì serve a progettare il brain, scrivere regole e playbook o interrogare un vault caricato; il lavoro quotidiano sul vault richiede un agente con accesso ai file (opzioni A, B, D, E).

### Opzione D: plugin per OpenAI Codex

```bash
codex plugin marketplace add Nexuss05/company-brain-skill
```
Poi aprite Codex, lanciate `/plugins`, scegliete **Company Brain** e installatelo. Aprite una nuova conversazione e usate `$company-brain`, oppure chiedete semplicemente di creare il company brain. Dentro un vault, Codex legge `AGENTS.md`.

### Opzione E: Cursor, GitHub Copilot, Gemini CLI e gli agenti compatibili

La skill segue il formato aperto [Agent Skills](https://agentskills.io) (`SKILL.md` + cartelle). Il modo più semplice per installarla in qualsiasi agente è la CLI [`skills`](https://github.com/vercel-labs/skills):

```bash
npx skills add Nexuss05/company-brain-skill              # chiede quali agenti usate
npx skills add Nexuss05/company-brain-skill -g -a codex  # un solo agente, per tutti i progetti
```

A mano basta copiare `skills/company-brain/` nella cartella delle skill dell'agente:

| Agente | Tutti i progetti | Un progetto |
|---|---|---|
| OpenAI Codex | `~/.codex/skills/` | `.agents/skills/` |
| Cursor | `~/.cursor/skills/` | `.agents/skills/` |
| GitHub Copilot | `~/.copilot/skills/` | `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.agents/skills/` |
| Windsurf | `~/.codeium/windsurf/skills/` | `.windsurf/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.agents/skills/` |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |

I percorsi vengono dalla CLI `skills` e cambiano con l'evoluzione degli agenti: se un agente non la trova, controllate la sua documentazione.

### Opzione F: ChatGPT, Gemini e qualsiasi AI (file unico)

Per gli assistenti che non leggono cartelle di skill, scaricate **[`dist/company-brain.md`](dist/company-brain.md)**: il flusso di lavoro e tutti i riferimenti in un solo file. Aggiungetelo come conoscenza a un GPT personalizzato, a una Gem di Gemini o a un progetto di Claude, oppure incollatelo in un file di regole, per progettare e interrogare un company brain. Creare e aggiornare il vault richiede gli script, quindi per quello serve un agente con accesso ai file.

### Ogni collega, una volta sola

Quando il brain esiste, ogni persona installa il plugin (o la skill), clona il vault e dice al proprio computer chi è:

```bash
git clone git@bitbucket.org:<workspace>/company-brain.git ~/company-brain
python3 ~/company-brain/_system/scripts/brain.py setup --vault ~/company-brain --person <id-della-persona>
```
Su Windows, in PowerShell, si usa `py` (o `python`) al posto di `python3`:
```powershell
git clone git@bitbucket.org:<workspace>/company-brain.git "$HOME\company-brain"
py "$HOME\company-brain\_system\scripts\brain.py" setup --vault "$HOME\company-brain" --person <id-della-persona>
```

## Come si usa

<p align="center"><img src="assets/use-it.it.png" alt="Chat di esempio: si chiede chi può entrare in un progetto per lavoro su Kubernetes; la skill risponde con le persone in ordine e i motivi" width="100%"></p>

Basta chiedere, per esempio:
- *"crea il company brain della nostra software house"*;
- *"importa persone e progetti da questo foglio"*;
- *"chi può entrare nel progetto pagamenti per due settimane di lavoro su Kubernetes?"*;
- *"chi è libero la settimana prossima?"* · *"chi conosce la valutazione degli LLM?"*;
- *"a che punto siamo con il portale clienti?"*;
- *"da lunedì Sara diventa PM dell'assistente clinico"*;
- *"ricordatelo per la prossima volta: i refresh token vanno ruotati a ogni uso"*;
- *"fammi vedere le ore di ieri"* · *"manda le mie ore su Jira"*;
- *"cosa c'è di vecchio nel brain?"* · *"apri la dashboard"*.

La skill si carica da sola quando la richiesta la riguarda. Potete anche chiamarla direttamente: `/company-brain` (come plugin: `/company-brain:company-brain`).

La prima volta Claude chiede le **impostazioni** dell'azienda: nome, lingua delle note, sistema di ticketing e accesso, hosting, admin. Vengono salvate nel vault (`brain.yaml`, `integrations/ticketing.yaml`), non nella skill. La skill non contiene dati di nessuna azienda.

La skill e la sua documentazione tecnica (`SKILL.md`, `references/`) sono in inglese; le note del vault sono nella lingua scelta alla creazione, italiano o inglese.

### Cosa Claude *non* fa da solo

Restano a voi, per scelta:
- assegnare persone ai progetti o cambiare allocazioni e PM;
- inviare ore che nessuno ha confermato, o toccare ore già inviate;
- salvare nel vault il testo delle conversazioni, segreti o dati personali sensibili (stipendi, salute, documenti d'identità);
- promuovere lezioni a regole aziendali, o cambiare le regole aziendali per chi non è admin;
- cancellare progetti, persone o storico (si chiudono, si disattivano, si archiviano);
- creare repository, installare il server MCP o pubblicare qualsiasi cosa.

## Struttura

```
.claude-plugin/               plugin di Claude Code + manifest del marketplace
.codex-plugin/, .agents/      plugin di Codex + manifest del marketplace (agents/openai.yaml: interfaccia di Codex)
hooks/                        contesto a inizio sessione, protezione dei file, raccolta delle ore, sincronizzazione Git
mcp-server/                   Dockerfile e guida per il server MCP centrale in sola lettura (Cloud Run)
dist/                         versione in un file unico + zip (creati da scripts/build-dist.sh)
tests/                        test end-to-end (python3 -m unittest)
assets/                       immagini del README; sorgenti HTML e script di rendering in assets/src/
skills/company-brain/
  SKILL.md                    il flusso di lavoro (sempre caricato)
  references/
    bootstrap.md              creare un company brain, importazioni, onboarding dei colleghi
    vault-schema.md           ogni cartella e ogni campo del front matter
    worklog.md                ore dalle sessioni AI, conferma, invio, privacy
    best-practices.md         lezioni: raccolta, promozione, suggerimento
    staffing.md               punteggi, carico, uso dei dati del ticketing
    deploy.md                 Bitbucket / GitHub / GitLab, Cloud Run, NAS
    governance.md             ruoli, file protetti, dati personali, segreti
    mcp-server.md             server MCP centrale in sola lettura
    dashboard.md              la dashboard HTML
    ticketing/                jira, linear, github, gitlab, azure-devops, youtrack, custom
  templates/                  il vault che la skill crea (file di sistema, dati, en + it)
  scripts/
    brain.py                  la CLI: init, update, setup, status, log, staffing, lesson, handover, worklog, report, dashboard…
    mcp_server.py             server MCP in sola lettura (stdio + HTTP)
    brainlib/                 la libreria che c'è dietro (solo libreria standard)
```
Claude legge solo i file di riferimento che servono alla richiesta. Ogni vault porta con sé una copia di `scripts/` in `_system/scripts/`.

## Requisiti

- **Python 3.8 o successivo** (solo libreria standard, niente `pip install`) e **Git**. Basta questo, su ogni sistema:

  | Sistema | Installare Python e Git | Lanciare gli script con |
  |---|---|---|
  | macOS | `brew install python git` (oppure l'installer di python.org e `xcode-select --install`) | `python3` |
  | Windows 10 / 11 | `winget install Python.Python.3.13 Git.Git` | `py` (o `python`) |
  | Ubuntu / Debian | `sudo apt install python3 git` | `python3` |
  | Arch / Manjaro | `sudo pacman -S python git` | `python3` |
  | Fedora / RHEL | `sudo dnf install python3 git` | `python3` |

  Su Windows, Git for Windows installa anche **Git Bash**, che Claude Code usa per eseguire gli hook del plugin. Senza Git Bash Claude Code ripiega su PowerShell e gli hook restano inattivi; tutto il resto funziona e le ore si raccolgono con `brain.py worklog collect`. Le note vengono scritte sempre con a capo Unix e il vault include un `.gitattributes`, così chi usa sistemi diversi non vede mai modifiche fasulle.
- Un agente AI: Claude Code per l'esperienza completa (hook), oppure qualsiasi agente che legge le Agent Skills.
- Facoltativi:
  - il server MCP del vostro sistema di ticketing (per esempio l'MCP Atlassian Rovo per Jira) o un token REST;
  - [Obsidian](https://obsidian.md) per sfogliare il vault;
  - Docker e la CLI di Google Cloud per il server MCP centrale.

## Contribuire

Issue e pull request sono benvenute. Usate il modulo **Skill feedback** per suggerimenti sbagliati, sistemi di ticketing mancanti o passaggi poco chiari. Prima di aprire una pull request lanciate `python3 -m unittest discover -s tests`. Ogni pull request esegue i test su macOS, Windows e Ubuntu (Python da 3.8 a 3.13); `main` è protetto e le modifiche entrano dopo la revisione del maintainer. Per segnalare problemi di sicurezza in privato leggete [SECURITY.md](SECURITY.md).

## Avvertenze

Progetto non affiliato ad Anthropic, OpenAI, Atlassian, Linear, GitHub, GitLab, Microsoft, JetBrains, Google o Obsidian. Le API dei sistemi di ticketing e i server MCP cambiano nel tempo: fate fede alla loro documentazione. La rilevazione automatica delle ore dei dipendenti è regolata in molti paesi (GDPR nell'UE; in Italia anche l'art. 4 dello Statuto dei Lavoratori): verificate con HR o con un consulente legale prima di attivarla. Nulla di quanto scritto qui è una consulenza legale.

## Licenza

MIT. Vedi [LICENSE](LICENSE).

---

<sub>Parole chiave: secondo cervello aziendale, knowledge base per software house, gestione della conoscenza del team, vault Obsidian aziendale, knowledge base Markdown su Git, contesto aziendale per AI, portfolio progetti, fasi di progetto, matrice delle competenze, mappatura delle competenze, pianificazione delle risorse, staffing, carico di lavoro del team, capacity planning, passaggio di consegne del PM, playbook di best practice, lezioni apprese, rilevazione automatica delle ore, worklog dalle sessioni AI, worklog Jira, Jira MCP, Atlassian Rovo MCP, Linear, GitHub Issues, time tracking GitLab, Azure DevOps, YouTrack, ticketing interno, server MCP, Model Context Protocol, Cloud Run, Bitbucket, NAS, Agent Skills, SKILL.md, skill per Claude Code, plugin per Claude Code, hook di Claude Code, skill per Codex, Cursor, GitHub Copilot, Gemini CLI, istruzioni per ChatGPT, Anthropic.</sub>
