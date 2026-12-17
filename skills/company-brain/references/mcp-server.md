# Central read-only MCP server

Agents with the vault checked out don't need a server: the skill reads the files. The MCP server is for everything else — a colleague who only wants answers, a manager on Claude Desktop, another agent or tool in the company — and serves the HTML dashboard.

The server is one standard-library file shipped with the skill and copied into every vault: `_system/scripts/mcp_server.py` (in the skill: `scripts/mcp_server.py`). It never writes to the vault.

## Tools

`brain_overview` · `list_projects` · `project_status` · `person_card` · `find_people` · `who_knows` · `team_load` · `lessons_for` · `hours_report` · `search_brain` · `read_note` · `health_check`. All are read-only (`readOnlyHint`). Paths are confined to the vault; `.git` and hidden files are refused.

## Local (stdio)

```bash
claude mcp add company-brain -- python3 ~/company-brain/_system/scripts/mcp_server.py
```

## Central (HTTP)

```bash
export BRAIN_MCP_TOKEN=$(openssl rand -hex 32)          # required, ≥ 24 chars
export BRAIN_GIT_URL=https://<read-only-token>@<git-host>/<org>/company-brain.git
export BRAIN_VAULT=/data/vault
python3 mcp_server.py --http --port 8080
```

- `POST /mcp` — MCP Streamable HTTP (JSON responses; protocol 2025-06-18, 2025-03-26, 2024-11-05). Bearer token required.
- `GET /dashboard` — the dashboard; browser login with any user name and the token as password.
- `GET /healthz` — liveness.
- The vault is cloned at start and pulled every `BRAIN_PULL_SECONDS` (300).
- `BRAIN_ALLOWED_ORIGINS` limits browser origins; requests from other origins get 403.

Clients:

```bash
claude mcp add --transport http company-brain https://<service>/mcp --header "Authorization: Bearer <token>"
```

Cloud Run deployment (Dockerfile, secrets, commands): `mcp-server/README.md` in the skill's repository. Summary: build the image from the repository root, store `BRAIN_MCP_TOKEN` and `BRAIN_GIT_URL` in Secret Manager, `gcloud run deploy --set-secrets ...`, min instances 0.

## Rules

- Ask before deploying anything or creating cloud resources; costs and exposure are the user's decision.
- Never deploy without a token, never with a token in the image or the repository.
- Use a Git token with read access to the vault repository only.
- Rotate the token when someone with access leaves.
