# Company Brain MCP server

A small, read-only [MCP](https://modelcontextprotocol.io) server that gives any MCP client — Claude Code, Claude Desktop, Codex, IDE agents — the company context from a Company Brain vault: portfolio, project status, people and skills, workload, best practices, hours.

It never writes to the vault. Changes happen in the vault, through the `company-brain` skill and Git.

- Python standard library only (3.8+): `skills/company-brain/scripts/mcp_server.py`, which every vault also carries in `_system/scripts/mcp_server.py`
- Transports: **stdio** (local) and **Streamable HTTP** (`POST /mcp`, JSON responses)
- `GET /dashboard`: the HTML dashboard, behind the same token
- `GET /healthz`: liveness

## Tools

| Tool | What it returns |
|---|---|
| `brain_overview` | Company overview, portfolio, roster, clients. Start here. |
| `list_projects` | Projects with phase, health, PM, next step (filters: phase, client, pm). |
| `project_status` | One project: STATUS, recent log, decisions, handovers. |
| `person_card` | An employee card with skills, availability and load. |
| `find_people` | Staffing suggestions for required skills, with the reasons. |
| `who_knows` | Who knows a skill, declared level plus evidence. |
| `team_load` | Everyone's load this week. |
| `lessons_for` | Best practices for a project, or the list by scope. |
| `hours_report` | Confirmed hours of a month by project, person, ticket. |
| `search_brain` | Full-text search in the notes. |
| `read_note` | Read a file or list a folder (paths are confined to the vault; `.git` and hidden files are refused). |
| `health_check` | What is stale or inconsistent. |

## Run locally (stdio)

```bash
python3 /path/to/vault/_system/scripts/mcp_server.py      # the vault it sits in
python3 skills/company-brain/scripts/mcp_server.py --vault /path/to/vault
```

Claude Code:

```bash
claude mcp add company-brain -- python3 /path/to/vault/_system/scripts/mcp_server.py
```

Locally you usually don't need it: the skill reads the vault directly. The server is for people and tools that don't have the vault checked out.

## Run centrally (HTTP)

```bash
export BRAIN_MCP_TOKEN=$(openssl rand -hex 32)
export BRAIN_GIT_URL=https://x-token-auth:<read-only-token>@bitbucket.org/<workspace>/<vault-repo>.git
export BRAIN_VAULT=/data/vault
python3 skills/company-brain/scripts/mcp_server.py --http --port 8080
```

| Variable | Meaning |
|---|---|
| `BRAIN_VAULT` | Where the vault is (or will be cloned). |
| `BRAIN_GIT_URL` | Clone the vault from this URL at start and `git pull --ff-only` every `BRAIN_PULL_SECONDS` (default 300). Use a **read-only** token or deploy key. |
| `BRAIN_MCP_TOKEN` | Required for HTTP: clients send `Authorization: Bearer <token>`. The dashboard accepts the same token as the Basic-auth password. The server refuses to start without one, or with one shorter than 24 characters. |
| `BRAIN_ALLOWED_ORIGINS` | Comma-separated browser origins allowed to call `/mcp`. Requests with any other `Origin` header get 403. |
| `PORT` / `HOST` | Listen address (default `0.0.0.0:8080`). |

Clients:

```bash
claude mcp add --transport http company-brain https://brain-mcp.example.com/mcp \
  --header "Authorization: Bearer $BRAIN_MCP_TOKEN"
```

## Deploy on Google Cloud Run

```bash
# from the repository root; Artifact Registry repository "brain" in europe-west1
IMAGE=europe-west1-docker.pkg.dev/<project>/brain/company-brain-mcp
docker build -f mcp-server/Dockerfile -t $IMAGE .
docker push $IMAGE

printf %s "$(openssl rand -hex 32)" | gcloud secrets create brain-mcp-token --data-file=-
printf %s "https://x-token-auth:<token>@bitbucket.org/<workspace>/<vault>.git" | gcloud secrets create brain-git-url --data-file=-

gcloud run deploy company-brain-mcp \
  --image $IMAGE --region europe-west1 \
  --min-instances 0 --max-instances 2 --memory 512Mi \
  --set-secrets BRAIN_MCP_TOKEN=brain-mcp-token:latest,BRAIN_GIT_URL=brain-git-url:latest \
  --allow-unauthenticated
```

The Cloud Run service account needs `roles/secretmanager.secretAccessor` on the two secrets.

`--allow-unauthenticated` lets the request reach the container, where the bearer token is checked. For a stricter setup put it behind Identity-Aware Proxy or an internal load balancer and keep the token as a second layer.

## Security notes

- Read-only by design: no tool writes, runs commands or reaches the network (except the vault `git pull`).
- The vault contains people data and hours: expose the server only to your company, rotate the token when someone leaves, and give the Git token read access to the vault repository only.
- Paths in `read_note` and `search_brain` are resolved and confined to the vault.
- Responses are `Cache-Control: no-store`; the dashboard is served with a restrictive Content-Security-Policy.
