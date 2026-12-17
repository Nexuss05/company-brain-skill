"""Pushing confirmed worklogs to a ticketing system over REST (access: rest).

Providers with direct push: jira, gitlab, youtrack, github (as a comment), custom (your endpoint).
Every other case (access: mcp or cli, linear, azure-devops) gets a plan that the agent executes with
the provider's own tools. Tokens come only from environment variables named in integrations/ticketing.yaml.
"""
import base64
import datetime
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from .ops import BrainError

REST_PROVIDERS = ("jira", "gitlab", "youtrack", "github", "custom")


def fmt_minutes(m):
    m = int(m)
    h, mm = divmod(m, 60)
    return ("%dh %dm" % (h, mm) if h and mm else "%dh" % h if h else "%dm" % mm)


def worklog_comment(e):
    return "⏱ worklog · %s · %s · %s\n%s" % (fmt_minutes(e["minutes"]), e["date"], e["author"], e.get("note", ""))


def _env(name, required=True):
    val = os.environ.get(name or "")
    if required and not val:
        raise BrainError("environment variable %s is not set (token for the ticketing system)" % name)
    return val


def _issue_number(key):
    m = re.search(r"(?:^|#)(\d+)$", str(key))
    return m.group(1) if m else None


def _repo_for(v, e):
    m = re.match(r"^([\w.-]+/[\w./-]+)#\d+$", str(e["key"]))
    if m:
        return m.group(1)
    p = v.project(e.get("project")) if e.get("project") else None
    return ((p.get("ticketing") or {}).get("project_key") if p else "") or ""


def build_requests(v, plan):
    """One HTTP request per entry (custom: one for all). Returns [(entry_ids, method, url, headers, body)]."""
    t = v.ticketing()
    prov = str(t.get("provider", "none"))
    rest = t.get("rest") or {}
    site = str(t.get("site") or "").rstrip("/")
    reqs = []
    if prov not in REST_PROVIDERS:
        raise BrainError("provider %s has no direct REST push: use the plan with its MCP server or CLI" % prov)
    if prov == "custom":
        url = rest.get("endpoint")
        if not url:
            raise BrainError("rest.endpoint is empty in integrations/ticketing.yaml")
        headers = {"Authorization": "Bearer " + _env(rest.get("token_env", "TICKETING_TOKEN")),
                   "Content-Type": "application/json"}
        body = {"entries": plan}
        return [([e["id"] for e in plan], "POST", url, headers, body)]
    for e in plan:
        if prov == "jira":
            ver = str(rest.get("api_version") or 3)
            url = "%s/rest/api/%s/issue/%s/worklog" % (site, ver, urllib.parse.quote(str(e["key"])))
            started = "%sT09:00:00.000%s" % (e["date"], datetime.datetime.now().astimezone().strftime("%z"))
            if ver == "2":
                headers = {"Authorization": "Bearer " + _env(rest.get("token_env", "TICKETING_TOKEN"))}
                body = {"timeSpentSeconds": int(e["minutes"]) * 60, "started": started, "comment": e.get("note", "")}
            else:
                user = _env(rest.get("user_env", "TICKETING_USER"))
                tok = _env(rest.get("token_env", "TICKETING_TOKEN"))
                headers = {"Authorization": "Basic " + base64.b64encode(("%s:%s" % (user, tok)).encode()).decode()}
                body = {"timeSpentSeconds": int(e["minutes"]) * 60, "started": started,
                        "comment": {"type": "doc", "version": 1, "content": [
                            {"type": "paragraph", "content": [{"type": "text", "text": e.get("note") or "Worklog"}]}]}}
        elif prov == "gitlab":
            num = _issue_number(e["key"])
            repo = _repo_for(v, e)
            if not num or not repo:
                raise BrainError("cannot resolve GitLab issue for %s (set ticketing.project_key in STATUS.md)" % e["key"])
            url = "%s/api/v4/projects/%s/issues/%s/notes" % (site or "https://gitlab.com", urllib.parse.quote(repo, safe=""), num)
            headers = {"PRIVATE-TOKEN": _env(rest.get("token_env", "GITLAB_TOKEN"))}
            body = {"body": "/spend %dm %s\n\n%s" % (int(e["minutes"]), e["date"], e.get("note", ""))}
        elif prov == "youtrack":
            url = "%s/api/issues/%s/timeTracking/workItems" % (site, urllib.parse.quote(str(e["key"])))
            headers = {"Authorization": "Bearer " + _env(rest.get("token_env", "YOUTRACK_TOKEN"))}
            d = datetime.datetime.strptime(e["date"], "%Y-%m-%d").replace(hour=12)
            body = {"duration": {"minutes": int(e["minutes"])}, "date": int(d.timestamp() * 1000), "text": e.get("note", "")}
        else:  # github
            num = _issue_number(e["key"])
            repo = _repo_for(v, e)
            if not num or not repo:
                raise BrainError("cannot resolve GitHub issue for %s (set ticketing.project_key = org/repo)" % e["key"])
            api = "https://api.github.com" if site in ("", "https://github.com") else site + "/api/v3"
            url = "%s/repos/%s/issues/%s/comments" % (api, repo, num)
            headers = {"Authorization": "Bearer " + _env(rest.get("token_env", "GITHUB_TOKEN")),
                       "Accept": "application/vnd.github+json"}
            body = {"body": worklog_comment(e)}
        headers["Content-Type"] = "application/json"
        reqs.append(([e["id"]], "POST", url, headers, body))
    return reqs


def redact(headers):
    return {k: ("***" if k.lower() in ("authorization", "private-token") else val) for k, val in headers.items()}


def push(v, plan, dry_run=False, timeout=20):
    """Send the plan. Returns (accepted_ids, errors, requests_shown)."""
    reqs = build_requests(v, plan)
    shown = [{"method": m, "url": u, "headers": redact(h), "body": b} for _, m, u, h, b in reqs]
    if dry_run:
        return [], [], shown
    accepted, errors = [], []
    for ids, method, url, headers, body in reqs:
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                if str(v.ticketing().get("provider")) == "custom":
                    try:
                        res = json.loads(raw or "{}")
                        accepted += [i for i in res.get("accepted", ids)]
                        errors += ["%s: %s" % (r.get("id"), r.get("reason")) for r in res.get("rejected", [])]
                    except ValueError:
                        accepted += ids
                else:
                    accepted += ids
        except urllib.error.HTTPError as ex:
            errors.append("%s → HTTP %s %s" % (", ".join(ids), ex.code, ex.read().decode("utf-8", "replace")[:200]))
        except (urllib.error.URLError, OSError) as ex:
            errors.append("%s → %s" % (", ".join(ids), ex))
    return accepted, errors, shown
