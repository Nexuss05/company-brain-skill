#!/usr/bin/env python3
"""Company Brain MCP server: read-only access to a company vault for any MCP client.

Transports
  stdio            python3 mcp_server.py --vault /path/to/vault
  Streamable HTTP  python3 mcp_server.py --http --port 8080   (POST /mcp, JSON responses)

HTTP also serves GET /healthz and GET /dashboard (the HTML dashboard).

Environment
  BRAIN_VAULT          path of the vault (default: --vault, else the vault this file sits in, else ./vault)
  BRAIN_GIT_URL        clone the vault from this Git URL into BRAIN_VAULT at start, then pull periodically
  BRAIN_PULL_SECONDS   seconds between pulls (default 300; 0 = never)
  BRAIN_MCP_TOKEN      required bearer token for /mcp and /dashboard over HTTP (refuses to start without it,
                       unless --insecure-no-auth is given for local testing)
  BRAIN_LIB            folder that contains brainlib (default: the folder of this file)
  PORT                 HTTP port (default 8080)

Standard library only. The server never writes to the vault.
"""
import argparse
import hmac
import json
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_NAME = "company-brain"
SERVER_VERSION = "1.0.0"
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_READ = 60000


def _import_brainlib(vault_root):
    cands = [os.environ.get("BRAIN_LIB"), HERE, os.path.join(vault_root or "", "_system", "scripts")]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "brainlib", "vault.py")):
            sys.path.insert(0, os.path.abspath(c))
            break
    import brainlib  # noqa: F401  (raises if not found)


# ------------------------------------------------------------------ vault sync

class VaultSource:
    def __init__(self, root, git_url=None, pull_seconds=300):
        self.root = os.path.abspath(root)
        self.git_url = git_url
        self.pull_seconds = pull_seconds
        self.lock = threading.Lock()
        self._vault = None
        self._last_pull = 0.0

    def prepare(self):
        if self.git_url and not os.path.isdir(os.path.join(self.root, ".git")):
            parent = os.path.dirname(self.root)
            if parent and not os.path.isdir(parent):
                os.makedirs(parent)
            subprocess.run(["git", "clone", "--depth", "1", "-q", self.git_url, self.root], check=True, timeout=300)
            self._last_pull = time.time()
        if not os.path.isfile(os.path.join(self.root, "brain.yaml")):
            raise SystemExit("no brain.yaml in %s: set BRAIN_VAULT or BRAIN_GIT_URL" % self.root)

    def vault(self):
        from brainlib.vault import Vault
        with self.lock:
            if self.git_url and self.pull_seconds and time.time() - self._last_pull > self.pull_seconds:
                self._last_pull = time.time()
                try:
                    subprocess.run(["git", "-C", self.root, "pull", "--ff-only", "-q"], timeout=60,
                                   capture_output=True)
                    self._vault = None
                except (OSError, subprocess.SubprocessError):
                    pass
            if self._vault is None:
                self._vault = Vault(self.root)
            else:
                self._vault.invalidate()
            return self._vault


# ------------------------------------------------------------------ tools

def _txt(obj):
    return obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, indent=1, default=str)


def _safe_path(v, rel):
    rel = str(rel or "").replace("\\", "/").lstrip("/")
    full = os.path.realpath(os.path.join(v.root, rel))
    root = os.path.realpath(v.root)
    nf, nr = os.path.normcase(full), os.path.normcase(root)
    if not (nf == nr or nf.startswith(nr.rstrip(os.sep) + os.sep)):
        raise ValueError("path outside the vault")
    parts = os.path.relpath(full, root).replace(os.sep, "/").split("/")
    if parts[0] in (".git", "_dashboard", ".brain") or any(p.startswith(".") and p not in (".",) for p in parts):
        raise ValueError("path not readable")
    return full


def t_overview(v, a):
    out = []
    for name in ("company/overview.md", "projects/_portfolio.md", "people/_roster.md", "clients/_index.md"):
        p = v.p(*name.split("/"))
        if os.path.isfile(p):
            with open(p, encoding="utf-8-sig") as f:
                out.append("# file: %s\n\n%s" % (name, f.read()[:15000]))
    return "\n\n".join(out) or "The vault is empty."


def t_list_projects(v, a):
    from brainlib.vault import days_between, today
    labels = v.phase_labels()
    rows = []
    for p in v.projects(active_only=not a.get("include_closed")):
        if a.get("phase") and p.get("phase") != a["phase"]:
            continue
        if a.get("client") and str(p.get("client")) != a["client"]:
            continue
        if a.get("pm") and str(p.get("pm")) != a["pm"]:
            continue
        rows.append({"code": p.id, "name": p.get("name"), "client": p.get("client"), "type": p.get("type"),
                     "phase": labels.get(p.get("phase"), p.get("phase")), "health": p.get("health"), "pm": p.get("pm"),
                     "next_step": p.get("next_step"), "updated": p.get("updated"),
                     "days_since_update": days_between(p.get("updated"), today())})
    return rows


def t_project_status(v, a):
    from brainlib.ops import read_log
    p = v.project(a.get("code"))
    if not p:
        raise ValueError("project %s not found" % a.get("code"))
    d = os.path.dirname(p.path)
    decisions = sorted(f[:-3] for f in os.listdir(os.path.join(d, "decisions")) if f.endswith(".md")) \
        if os.path.isdir(os.path.join(d, "decisions")) else []
    with open(p.path, encoding="utf-8-sig") as f:
        body = f.read()
    return {"status": p.fm, "status_page": body.split("---", 2)[-1][:8000], "log": read_log(v, p.id, limit=int(a.get("log_lines") or 15)),
            "decisions": decisions, "handovers": sorted(f for f in os.listdir(d) if f.startswith("HANDOVER-"))}


def t_person(v, a):
    p = v.person(a.get("id"))
    if not p:
        raise ValueError("person %s not found" % a.get("id"))
    from brainlib import staffing
    load = next((r for r in staffing.load(v) if r["person"] == p.id), None)
    return {"card": p.fm, "notes": p.body[:6000], "load": load}


def t_find_people(v, a):
    from brainlib import staffing
    from brainlib.ops import parse_skills
    req = a.get("skills")
    if isinstance(req, dict):
        req = {str(k).lower(): float(x) for k, x in req.items()}
    else:
        req = parse_skills(str(req or ""))
    if not req:
        raise ValueError("give skills, e.g. {\"kubernetes\": 3, \"terraform\": 2} or \"kubernetes:3,terraform:2\"")
    return staffing.suggest(v, req, hours=a.get("hours"), project=a.get("project"), include_all=bool(a.get("include_all")),
                            limit=int(a.get("limit") or 8))


def t_who_knows(v, a):
    from brainlib import staffing
    return staffing.who_knows(v, a.get("skill", ""), min_level=float(a.get("min_level") or 1))


def t_team_load(v, a):
    from brainlib import staffing
    return staffing.load(v, a.get("on"))


def t_lessons(v, a):
    from brainlib import lessons
    if a.get("project"):
        return lessons.for_context(v, a["project"], limit=int(a.get("limit") or 8))
    out = []
    for l in lessons.listing(v, scope=a.get("scope")):
        out.append(dict(l.fm, path=v.rel(l.path), do=lessons.summary(l)))
    return out[: int(a.get("limit") or 50)]


def t_hours(v, a):
    from brainlib import worklog
    return worklog.report(v, month=a.get("month"), project=a.get("project"), person=a.get("person"))


def t_search(v, a):
    q = str(a.get("query") or "").strip()
    if len(q) < 2:
        raise ValueError("query too short")
    terms = [t.lower() for t in re.findall(r"\w[\w.-]*", q)]
    folder = str(a.get("folder") or "").strip("/")
    base = _safe_path(v, folder) if folder else v.root
    hits = []
    for dirpath, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("_dashboard", "worklog", "_system")]
        for f in files:
            if not f.endswith((".md", ".yaml", ".yml")):
                continue
            full = os.path.join(dirpath, f)
            try:
                with open(full, encoding="utf-8-sig") as fh:
                    text = fh.read()
            except (OSError, UnicodeDecodeError):
                continue
            low = text.lower()
            score = sum(low.count(t) for t in terms)
            if not score or not all(t in low for t in terms):
                continue
            lines = [l.strip() for l in text.splitlines() if any(t in l.lower() for t in terms)][:3]
            hits.append({"path": v.rel(full), "score": score, "lines": [l[:200] for l in lines]})
    hits.sort(key=lambda h: -h["score"])
    return hits[: int(a.get("limit") or 15)]


def t_read(v, a):
    full = _safe_path(v, a.get("path"))
    if os.path.isdir(full):
        return sorted(f + ("/" if os.path.isdir(os.path.join(full, f)) else "") for f in os.listdir(full) if not f.startswith("."))
    with open(full, encoding="utf-8-sig", errors="replace") as f:
        text = f.read()
    return text if len(text) <= MAX_READ else text[:MAX_READ] + "\n\n[truncated]"


def t_health(v, a):
    from brainlib import health
    return health.check(v)


TOOLS = [
    ("brain_overview", "Company overview, active portfolio, people roster and clients in one call. Start here.", {}, [], t_overview),
    ("list_projects", "Projects with phase, health, PM and next step. Filters are optional.",
     {"phase": {"type": "string"}, "client": {"type": "string"}, "pm": {"type": "string", "description": "person id"},
      "include_closed": {"type": "boolean"}}, [], t_list_projects),
    ("project_status", "Full status of one project: STATUS front matter and page, recent log, decisions, handovers.",
     {"code": {"type": "string", "description": "project code, e.g. ACME-PORTAL"}, "log_lines": {"type": "integer"}}, ["code"], t_project_status),
    ("person_card", "An employee card: role, areas, skills with levels, availability and current load.",
     {"id": {"type": "string", "description": "person id, e.g. mario-rossi"}}, ["id"], t_person),
    ("find_people", "Suggest people for work that needs skills: transparent score from skills, availability and experience. Suggests, never assigns.",
     {"skills": {"description": "{\"kubernetes\": 3} or \"kubernetes:3,terraform:2\"", "type": ["object", "string"]},
      "hours": {"type": "number", "description": "hours per week needed"}, "project": {"type": "string"},
      "include_all": {"type": "boolean"}, "limit": {"type": "integer"}}, ["skills"], t_find_people),
    ("who_knows", "People who know a skill, with declared level and evidence from approved lessons and projects.",
     {"skill": {"type": "string"}, "min_level": {"type": "number"}}, ["skill"], t_who_knows),
    ("team_load", "Workload of everyone this week: declared allocation, confirmed hours, free hours.",
     {"on": {"type": "string", "description": "date YYYY-MM-DD, default today"}}, [], t_team_load),
    ("lessons_for", "Best practices: for a project (ranked for its type and stack) or the list by scope.",
     {"project": {"type": "string"}, "scope": {"type": "string", "enum": ["candidate", "project", "playbook", "company", "archived"]},
      "limit": {"type": "integer"}}, [], t_lessons),
    ("hours_report", "Confirmed hours of a month by project, person and ticket, with budget use.",
     {"month": {"type": "string", "description": "YYYY-MM"}, "project": {"type": "string"}, "person": {"type": "string"}}, [], t_hours),
    ("search_brain", "Full-text search in the vault's notes (all terms must match). Returns paths and matching lines.",
     {"query": {"type": "string"}, "folder": {"type": "string", "description": "limit to a folder, e.g. projects"},
      "limit": {"type": "integer"}}, ["query"], t_search),
    ("read_note", "Read a file or list a folder of the vault by relative path, e.g. company/rules.md or projects/.",
     {"path": {"type": "string"}}, ["path"], t_read),
    ("health_check", "What is stale or inconsistent in the vault, with suggested fixes.", {}, [], t_health),
]
TOOL_MAP = {t[0]: t for t in TOOLS}


def tool_list():
    out = []
    for name, desc, props, req, _ in TOOLS:
        out.append({"name": name, "description": desc,
                    "inputSchema": {"type": "object", "properties": props, "required": req, "additionalProperties": False},
                    "annotations": {"readOnlyHint": True, "openWorldHint": False}})
    return out


# ------------------------------------------------------------------ JSON-RPC

class Handler:
    def __init__(self, source):
        self.source = source

    def handle(self, msg):
        """Returns a response dict, or None for notifications."""
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
        mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
        if mid is None:
            return None
        try:
            if method == "initialize":
                req = params.get("protocolVersion")
                v = self.source.vault()
                result = {"protocolVersion": req if req in PROTOCOLS else PROTOCOLS[0],
                          "capabilities": {"tools": {"listChanged": False}},
                          "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                          "instructions": ("Read-only company brain of %s. Call brain_overview first; then project_status, "
                                           "person_card, find_people, lessons_for or search_brain as needed. Changes to the "
                                           "brain are made in the vault with the company-brain skill, not here." % v.company)}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": tool_list()}
            elif method == "tools/call":
                name = params.get("name")
                if name not in TOOL_MAP:
                    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "unknown tool %s" % name}}
                args = params.get("arguments") or {}
                try:
                    data = TOOL_MAP[name][4](self.source.vault(), args)
                    result = {"content": [{"type": "text", "text": _txt(data)}], "isError": False}
                except (ValueError, KeyError, TypeError) as e:
                    result = {"content": [{"type": "text", "text": "Error: %s" % e}], "isError": True}
            elif method in ("resources/list", "prompts/list"):
                result = {method.split("/")[0]: []}
            else:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found: %s" % method}}
            return {"jsonrpc": "2.0", "id": mid, "result": result}
        except Exception as e:  # noqa
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": "internal error: %s" % e}}


def serve_stdio(handler):
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            if isinstance(msg, list):
                resp = [r for r in (handler.handle(m) for m in msg) if r is not None] or None
            else:
                resp = handler.handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def make_http_handler(handler, token, dashboard_user="brain"):
    class H(BaseHTTPRequestHandler):
        server_version = "company-brain-mcp/" + SERVER_VERSION

        def log_message(self, fmt, *args):
            sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

        def _send(self, code, body, ctype="application/json", extra=None):
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, val in (extra or {}).items():
                self.send_header(k, val)
            self.end_headers()
            self.wfile.write(data)

        def _authorized(self, allow_basic=False):
            if token is None:
                return True
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Bearer ") and hmac.compare_digest(auth[7:].strip(), token):
                return True
            if allow_basic and auth.startswith("Basic "):
                import base64
                try:
                    user, _, pw = base64.b64decode(auth[6:]).decode("utf-8").partition(":")
                except (ValueError, UnicodeDecodeError):
                    return False
                return hmac.compare_digest(pw, token)
            return False

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/healthz":
                return self._send(200, '{"ok":true}')
            if path in ("/dashboard", "/dashboard/"):
                if not self._authorized(allow_basic=True):
                    return self._send(401, "authentication required", "text/plain",
                                      {"WWW-Authenticate": 'Basic realm="company-brain", charset="UTF-8"'})
                from brainlib import dashboard
                return self._send(200, dashboard.build_html(handler.source.vault()), "text/html; charset=utf-8",
                                  {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:"})
            if path == "/mcp":
                return self._send(405, '{"error":"use POST"}', extra={"Allow": "POST"})
            return self._send(404, '{"error":"not found"}')

        def do_DELETE(self):
            return self._send(405, '{"error":"sessions are not used"}', extra={"Allow": "POST"})

        def do_POST(self):
            if self.path.split("?", 1)[0] != "/mcp":
                return self._send(404, '{"error":"not found"}')
            origin = self.headers.get("Origin")
            allowed = [o.strip() for o in os.environ.get("BRAIN_ALLOWED_ORIGINS", "").split(",") if o.strip()]
            if origin and origin not in allowed:
                return self._send(403, '{"error":"origin not allowed"}')
            if not self._authorized():
                return self._send(401, '{"error":"unauthorized"}', extra={"WWW-Authenticate": "Bearer"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 1000000:
                    return self._send(413, '{"error":"too large"}')
                msg = json.loads(self.rfile.read(n).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return self._send(400, json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}))
            if isinstance(msg, list):
                resp = [r for r in (handler.handle(m) for m in msg) if r is not None]
                if not resp:
                    return self._send(202, "")
            else:
                resp = handler.handle(msg)
                if resp is None:
                    return self._send(202, "")
            return self._send(200, json.dumps(resp, ensure_ascii=False))

    return H


def _utf8_stdio():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    _utf8_stdio()
    ap = argparse.ArgumentParser(description="Company Brain MCP server (read-only)")
    inside = os.path.dirname(os.path.dirname(HERE))  # <vault>/_system/scripts/mcp_server.py
    default_vault = inside if os.path.isfile(os.path.join(inside, "brain.yaml")) else os.path.join(os.getcwd(), "vault")
    ap.add_argument("--vault", default=os.environ.get("BRAIN_VAULT") or default_vault)
    ap.add_argument("--http", action="store_true", help="serve Streamable HTTP instead of stdio")
    ap.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    ap.add_argument("--insecure-no-auth", action="store_true", help="HTTP without a token (local testing only)")
    a = ap.parse_args(argv)
    src = VaultSource(a.vault, os.environ.get("BRAIN_GIT_URL"), int(os.environ.get("BRAIN_PULL_SECONDS", "300")))
    src.prepare()
    _import_brainlib(src.root)
    handler = Handler(src)
    if not a.http:
        serve_stdio(handler)
        return 0
    token = os.environ.get("BRAIN_MCP_TOKEN")
    if not token and not a.insecure_no_auth:
        raise SystemExit("BRAIN_MCP_TOKEN is not set: refusing to serve the company brain over HTTP without authentication")
    if token and len(token) < 24:
        raise SystemExit("BRAIN_MCP_TOKEN is too short: use at least 24 random characters (e.g. `openssl rand -hex 32`)")
    httpd = ThreadingHTTPServer((a.host, a.port), make_http_handler(handler, token if token else None))
    sys.stderr.write("company-brain MCP on http://%s:%d/mcp (vault %s)\n" % (a.host, a.port, src.root))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
