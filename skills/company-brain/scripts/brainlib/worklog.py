"""Worklog: hours from AI session logs, a daily draft the person confirms, then the ticketing system.

What is read from session logs: timestamps, working folder, Git branch, ticket keys and paths of touched files.
The text of prompts and answers is never stored: ticket keys are extracted in memory and the text is dropped.
Raw sessions stay in ~/.company-brain/sessions; only confirmed entries go to the vault (worklog/<YYYY-MM>/<person>.jsonl).
"""
import datetime
import glob
import io
import json
import math
import os
import re

from .ops import BrainError
from .vault import is_under, load_user_config, parse_date, read_text, safe_relpath, state_dir, today, write_text

EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit", "Create", "str_replace_based_edit_tool")
_PATCH_FILE = re.compile(r"\*\*\* (?:Update|Add|Delete) File: (.+)")


# ------------------------------------------------------------------ local state

def _dir(*parts):
    d = os.path.join(state_dir(), *parts)
    if not os.path.isdir(d):
        os.makedirs(d)
    return d


def _load_json(path, default):
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save_json(path, data):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def _settings(v):
    w = (v.ticketing().get("worklog") or {}) if v else {}
    return {
        "enabled": w.get("enabled", True) is not False,
        "push": str(w.get("push", "confirm")),
        "idle": float(w.get("idle_minutes") or 15),
        "rounding": int(w.get("rounding_minutes") or 15),
        "min": float(w.get("min_minutes") or 15),
        "internal_issue": w.get("internal_issue") or "",
    }


def enabled(v):
    cfg = load_user_config()
    if (cfg.get("worklog") or {}).get("enabled") is False:
        return False
    return _settings(v)["enabled"]


# ------------------------------------------------------------------ parsing session logs

def _ts(s):
    if not s:
        return None
    try:
        s = str(s).replace("Z", "+00:00")
        d = datetime.datetime.fromisoformat(s[:32])
        if d.tzinfo is None:
            d = d.replace(tzinfo=datetime.timezone.utc)
        return d
    except ValueError:
        return None


def _texts(content):
    if isinstance(content, str):
        yield content
    elif isinstance(content, list):
        for b in content:
            if isinstance(b, dict) and b.get("type") in ("text", "input_text") and isinstance(b.get("text"), str):
                yield b["text"]


def parse_claude(path):
    """Events from a Claude Code transcript (.jsonl). Returns (session_id, events)."""
    sid = os.path.splitext(os.path.basename(path))[0]
    events = []
    with io.open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            ts = _ts(o.get("timestamp"))
            if not ts:
                continue
            sid = o.get("sessionId") or sid
            ev = {"ts": ts, "cwd": o.get("cwd"), "branch": o.get("gitBranch"), "text": "", "files": []}
            msg = o.get("message") or {}
            content = msg.get("content")
            if o.get("type") == "user" and not o.get("isMeta"):
                ev["text"] = " ".join(_texts(content))[:4000]
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        inp = b.get("input") or {}
                        fp = inp.get("file_path") or inp.get("notebook_path") or inp.get("path")
                        if fp and b.get("name") in EDIT_TOOLS:
                            ev["files"].append(fp)
            events.append(ev)
    return sid, events


def parse_codex(path):
    sid = os.path.splitext(os.path.basename(path))[0]
    events = []
    cwd, branch = None, None
    with io.open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            ts = _ts(o.get("timestamp"))
            p = o.get("payload") if isinstance(o.get("payload"), dict) else o
            if isinstance(p, dict):
                if p.get("id") and o.get("type") == "session_meta":
                    sid = p.get("id")
                cwd = p.get("cwd") or cwd
                g = p.get("git") if isinstance(p.get("git"), dict) else {}
                branch = g.get("branch") or branch
            if not ts:
                continue
            ev = {"ts": ts, "cwd": cwd, "branch": branch, "text": "", "files": []}
            if isinstance(p, dict):
                if p.get("type") == "message" and p.get("role") == "user":
                    ev["text"] = " ".join(_texts(p.get("content")))[:4000]
                args = p.get("arguments") or p.get("input") or ""
                if isinstance(args, str) and "*** " in args:
                    ev["files"] += [m.strip() for m in _PATCH_FILE.findall(args)]
            events.append(ev)
    return sid, events


# ------------------------------------------------------------------ blocks

def build_blocks(v, events, idle_minutes=15, user_cfg=None):
    """Attribute the time between events to (project, ticket). Pauses longer than idle_minutes don't count."""
    events = sorted([e for e in events if e.get("ts")], key=lambda e: e["ts"])
    pattern = v.ticket_pattern()
    proj_cache = {}

    def project_for(path):
        if not path:
            return None
        if path not in proj_cache:
            p = v.project_for_path(path, user_cfg)
            if p is None and is_under(path, v.root):
                proj_cache[path] = "internal"
            else:
                proj_cache[path] = p.id if p else None
        return proj_cache[path]

    ctx_project, ctx_ticket, ctx_branch, mentioned = None, None, None, None
    contexts = []
    files = {}
    for e in events:
        proj = None
        for fp in e.get("files") or []:
            proj = project_for(fp if os.path.isabs(fp) else os.path.join(e.get("cwd") or "", fp))
            if proj:
                files.setdefault(proj, set()).add(_short(v, fp, e.get("cwd")))
        proj = proj or project_for(e.get("cwd"))
        if proj:
            ctx_project = proj
        if e.get("branch") and e.get("branch") != ctx_branch:
            ctx_branch = e.get("branch")
            mentioned = None
        if e.get("text"):
            keys = [m.group(1) for m in pattern.finditer(e["text"])]
            if keys:
                mentioned = keys[-1]
        ctx_ticket = v.ticket_from_branch(ctx_branch) or mentioned
        contexts.append((e["ts"], ctx_project, ctx_ticket if ctx_project else None))
    blocks = []
    idle = datetime.timedelta(minutes=idle_minutes)
    for i in range(len(contexts) - 1):
        ts, proj, ticket = contexts[i]
        nxt = contexts[i + 1][0]
        gap = nxt - ts
        if not proj or gap <= datetime.timedelta(0) or gap > idle:
            continue
        minutes = gap.total_seconds() / 60.0
        if blocks and blocks[-1]["project"] == proj and blocks[-1]["ticket"] == ticket and blocks[-1]["_end"] == ts:
            blocks[-1]["minutes"] += minutes
            blocks[-1]["_end"] = nxt
        else:
            blocks.append({"project": proj, "ticket": ticket, "_start": ts, "_end": nxt, "minutes": minutes})
    out = []
    for b in blocks:
        start = b["_start"].astimezone()
        out.append({"project": b["project"], "ticket": b["ticket"], "start": start.isoformat(timespec="minutes"),
                    "end": b["_end"].astimezone().isoformat(timespec="minutes"), "date": start.date().isoformat(),
                    "minutes": round(b["minutes"], 1)})
    return out, {k: sorted(s)[:40] for k, s in files.items()}


def _short(v, fp, cwd):
    full = fp if os.path.isabs(fp) else os.path.join(cwd or "", fp)
    if is_under(full, v.root):
        return safe_relpath(full, v.root).replace(os.sep, "/")
    from .vault import git_toplevel
    top = git_toplevel(os.path.dirname(full)) if os.path.isdir(os.path.dirname(full)) else None
    return safe_relpath(full, top).replace(os.sep, "/") if top else os.path.basename(full)


# ------------------------------------------------------------------ collect

def claude_logs_dir():
    if os.environ.get("CLAUDE_PROJECTS_DIR"):
        return os.environ["CLAUDE_PROJECTS_DIR"]
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(base, "projects")


def codex_logs_dir():
    if os.environ.get("CODEX_SESSIONS_DIR"):
        return os.environ["CODEX_SESSIONS_DIR"]
    base = os.environ.get("CODEX_HOME") or os.path.join(os.path.expanduser("~"), ".codex")
    return os.path.join(base, "sessions")


def _store_session(v, source, sid, events, person):
    s = _settings(v)
    blocks, files = build_blocks(v, events, s["idle"])
    if not blocks:
        return None
    month = blocks[0]["date"][:7]
    rec = {"session": sid, "source": source, "person": person, "blocks": blocks, "files": files,
           "collected": datetime.datetime.now().replace(microsecond=0).isoformat()}
    path = os.path.join(_dir("sessions", month), "%s-%s.json" % (source, re.sub(r"[^A-Za-z0-9_.-]", "_", sid)))
    _save_json(path, rec)
    st = _load_json(os.path.join(state_dir(), "state.json"), {})
    days = st.setdefault("days", {})
    for b in blocks:
        days.setdefault(b["date"], "collected")
    _save_json(os.path.join(state_dir(), "state.json"), st)
    return path


def collect(v, transcript=None, days=7, codex=True, claude=True):
    person = load_user_config().get("person")
    if not person:
        raise BrainError("no person on this machine: run `brain.py setup --person <id>` first")
    if not enabled(v):
        return []
    written = []
    if transcript:
        sid, ev = parse_claude(transcript)
        p = _store_session(v, "claude", sid, ev, person)
        return [p] if p else []
    cutoff = datetime.datetime.now().timestamp() - days * 86400
    if claude:
        for f in glob.glob(os.path.join(claude_logs_dir(), "*", "*.jsonl")):
            try:
                if os.path.getmtime(f) < cutoff:
                    continue
                sid, ev = parse_claude(f)
                p = _store_session(v, "claude", sid, ev, person)
                if p:
                    written.append(p)
            except OSError:
                continue
    if codex:
        for f in glob.glob(os.path.join(codex_logs_dir(), "**", "rollout-*.jsonl"), recursive=True):
            try:
                if os.path.getmtime(f) < cutoff:
                    continue
                sid, ev = parse_codex(f)
                p = _store_session(v, "codex", sid, ev, person)
                if p:
                    written.append(p)
            except OSError:
                continue
    return written


def sessions_for(date):
    """Session records that may contain blocks of `date` (its month and the previous one)."""
    out = []
    d0 = parse_date(date)
    prev = (d0.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
    for month in (prev, date[:7]):
        d = os.path.join(state_dir(), "sessions", month)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                rec = _load_json(os.path.join(d, f), None)
                if rec and any(b.get("date") == date for b in rec.get("blocks", [])):
                    out.append(rec)
    return out


# ------------------------------------------------------------------ draft

def _draft_path(date):
    return os.path.join(_dir("drafts"), "%s.json" % date)


def _round_up(minutes, step):
    return int(math.ceil(minutes / float(step)) * step) if step else int(round(minutes))


def _day_log_notes(v, project, date, person):
    from .ops import read_log
    if not project or project == "internal":
        return []
    out = []
    for l in read_log(v, project, limit=200):
        parts = [x.strip() for x in l[2:].split(" · ", 3)]
        if len(parts) == 4 and parts[0] == date and parts[1] == person:
            out.append(parts[3])
    return out


def draft(v, date=None, regenerate=True):
    date = date or today()
    person = load_user_config().get("person") or ""
    s = _settings(v)
    path = _draft_path(date)
    d = _load_json(path, {"date": date, "person": person, "status": "draft", "manual": [], "overrides": {}})
    if d.get("status") in ("confirmed", "pushed") and not regenerate:
        return d
    totals, files = {}, {}
    for rec in sessions_for(date):
        for b in rec.get("blocks", []):
            if b.get("date") != date:
                continue
            key = "%s|%s" % (b["project"], b.get("ticket") or "")
            totals[key] = totals.get(key, 0.0) + float(b["minutes"])
        for proj, fl in (rec.get("files") or {}).items():
            files.setdefault(proj, set()).update(fl)
    entries = []
    for key, raw in sorted(totals.items()):
        proj, ticket = key.split("|", 1)
        ov = (d.get("overrides") or {}).get(key, {})
        if ov.get("dropped"):
            continue
        minutes = ov.get("minutes") or _round_up(raw, s["rounding"])
        if minutes < s["min"] and not ov.get("minutes"):
            continue
        notes = _day_log_notes(v, proj, date, person)
        if notes:
            note = "; ".join(notes)[:240]
        else:
            fl = sorted(files.get(proj, []))
            note = ("Edited " + ", ".join(fl[:4]) + (" (+%d)" % (len(fl) - 4) if len(fl) > 4 else "")) if fl else "AI-assisted work"
        entries.append({"key": key, "project": proj, "ticket": ov.get("ticket", ticket) or None, "minutes": int(minutes),
                        "raw_minutes": round(raw, 1), "note": ov.get("note") or note, "source": "auto"})
    for m in d.get("manual", []):
        entries.append(dict(m, source="manual"))
    for i, e in enumerate(entries, 1):
        e["n"] = i
    d["entries"] = entries
    d["person"] = person
    if d.get("status") not in ("confirmed", "pushed"):
        d["status"] = "draft"
    _save_json(path, d)
    return d


def edit_draft(v, date, n, minutes=None, note=None, ticket=None, drop=False):
    d = draft(v, date)
    target = next((e for e in d["entries"] if e["n"] == int(n)), None)
    if not target:
        raise BrainError("no entry %s in the draft of %s" % (n, date))
    if target["source"] == "manual":
        manual = d.get("manual", [])
        for m in manual:
            if m.get("id") == target.get("id"):
                if drop:
                    manual.remove(m)
                    break
                if minutes is not None:
                    m["minutes"] = int(minutes)
                if note is not None:
                    m["note"] = note
                if ticket is not None:
                    m["ticket"] = ticket
                break
    else:
        ov = d.setdefault("overrides", {}).setdefault(target["key"], {})
        if drop:
            ov["dropped"] = True
        if minutes is not None:
            ov["minutes"] = int(minutes)
        if note is not None:
            ov["note"] = note
        if ticket is not None:
            ov["ticket"] = ticket
    d["status"] = "draft"
    _save_json(_draft_path(date), d)
    return draft(v, date)


def add_manual(v, project, minutes, note, ticket=None, date=None):
    date = date or today()
    p = v.project(project) if project and project != "internal" else None
    if project and project != "internal" and not p:
        raise BrainError("project %s not found" % project)
    d = draft(v, date)
    entry = {"id": "m%d" % int(datetime.datetime.now().timestamp() * 1000),
             "project": p.id if p else "internal", "ticket": ticket or None, "minutes": int(minutes),
             "note": note or "", "key": "manual"}
    d.setdefault("manual", []).append(entry)
    d["status"] = "draft"
    _save_json(_draft_path(date), d)
    st = _load_json(os.path.join(state_dir(), "state.json"), {})
    st.setdefault("days", {}).setdefault(date, "collected")
    _save_json(os.path.join(state_dir(), "state.json"), st)
    return draft(v, date)


# ------------------------------------------------------------------ confirm / push

def _month_file(v, date, person):
    return v.p("worklog", date[:7], "%s.jsonl" % person)


def _read_month(path):
    if not os.path.exists(path):
        return []
    out = []
    for line in read_text(path).splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _write_month(path, entries):
    entries.sort(key=lambda e: (e.get("date", ""), e.get("id", "")))
    write_text(path, "".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in entries))


def confirm(v, date=None, force=False):
    date = date or today()
    person = load_user_config().get("person")
    if not person:
        raise BrainError("no person on this machine: run `brain.py setup --person <id>`")
    d = draft(v, date)
    path = _month_file(v, date, person)
    existing = _read_month(path)
    pushed_today = [e for e in existing if e.get("date") == date and e.get("pushed")]
    if pushed_today and not force:
        raise BrainError("%d entries of %s are already pushed; use --force to add the new ones alongside" % (len(pushed_today), date))
    keep = [e for e in existing if e.get("date") != date or e.get("pushed")]
    new = []
    base = len(pushed_today)
    for i, e in enumerate(d["entries"], 1):
        new.append({"id": "%s-%s-%d" % (date, person, base + i), "date": date, "person": person,
                    "project": e["project"], "ticket": e.get("ticket"), "minutes": int(e["minutes"]),
                    "note": e.get("note", ""), "source": e.get("source", "auto"), "pushed": False})
    _write_month(path, keep + new)
    d["status"] = "confirmed"
    _save_json(_draft_path(date), d)
    st = _load_json(os.path.join(state_dir(), "state.json"), {})
    st.setdefault("days", {})[date] = "confirmed"
    _save_json(os.path.join(state_dir(), "state.json"), st)
    return new, path


def _issue_for(v, e):
    if e.get("ticket"):
        return e["ticket"]
    p = v.project(e.get("project")) if e.get("project") else None
    if p:
        di = (p.get("ticketing") or {}).get("default_issue")
        if di:
            return di
    return _settings(v)["internal_issue"] or None


def push_plan(v, date=None, person=None):
    date = date or today()
    person = person or load_user_config().get("person")
    entries = [e for e in _read_month(_month_file(v, date, person)) if e.get("date") == date and not e.get("pushed")]
    plan, internal = [], []
    for e in entries:
        key = _issue_for(v, e)
        p = v.person(person)
        item = {"id": e["id"], "key": key, "minutes": e["minutes"], "date": date, "note": e.get("note", ""),
                "author": person, "ticketing_user": (p.get("ticketing_user") if p else "") or "",
                "project": e.get("project")}
        (plan if key else internal).append(item)
    return plan, internal


def mark_pushed(v, date, ids=None, all_entries=False, person=None):
    person = person or load_user_config().get("person")
    path = _month_file(v, date, person)
    entries = _read_month(path)
    n = 0
    for e in entries:
        if e.get("date") == date and not e.get("pushed") and (all_entries or (ids and e.get("id") in ids)):
            e["pushed"] = True
            e["pushed_at"] = datetime.datetime.now().replace(microsecond=0).isoformat()
            n += 1
    _write_month(path, entries)
    if n:
        left = [e for e in entries if e.get("date") == date and not e.get("pushed")]
        if not left:
            st = _load_json(os.path.join(state_dir(), "state.json"), {})
            st.setdefault("days", {})[date] = "pushed"
            _save_json(os.path.join(state_dir(), "state.json"), st)
            dp = _draft_path(date)
            dd = _load_json(dp, None)
            if dd:
                dd["status"] = "pushed"
                _save_json(dp, dd)
    return n


def pending(v, before=None):
    """Days with collected but unconfirmed hours, and days confirmed but not pushed (before `before`)."""
    before = before or today()
    st = _load_json(os.path.join(state_dir(), "state.json"), {})
    unconfirmed = sorted(d for d, s in (st.get("days") or {}).items() if s == "collected" and d < before)
    unpushed = sorted(d for d, s in (st.get("days") or {}).items() if s == "confirmed" and d < before)
    if _settings(v)["push"] == "off" or str(v.ticketing().get("provider", "none")) == "none":
        unpushed = []
    return unconfirmed[-7:], unpushed[-7:]


# ------------------------------------------------------------------ report

def report(v, month=None, project=None, person=None):
    month = month or today()[:7]
    entries = v.worklog_entries(month=month, person=person, project=project)
    by_project, by_person, by_ticket = {}, {}, {}
    total = 0.0
    for e in entries:
        h = float(e.get("minutes") or 0) / 60.0
        total += h
        by_project[e.get("project") or "?"] = by_project.get(e.get("project") or "?", 0) + h
        by_person[e.get("person") or "?"] = by_person.get(e.get("person") or "?", 0) + h
        if e.get("ticket"):
            k = "%s %s" % (e.get("project"), e["ticket"])
            by_ticket[k] = by_ticket.get(k, 0) + h
    budgets = {}
    for code in by_project:
        p = v.project(code)
        if p and p.get("budget_hours"):
            all_hours = sum(float(x.get("minutes") or 0) for x in v.worklog_entries(project=code)) / 60.0
            budgets[code] = {"budget": float(p.get("budget_hours")), "used_total": round(all_hours, 1),
                             "pct": round(all_hours / float(p.get("budget_hours")) * 100, 1)}
    r = lambda d: {k: round(x, 2) for k, x in sorted(d.items(), key=lambda kv: -kv[1])}
    return {"month": month, "total_hours": round(total, 2), "by_project": r(by_project), "by_person": r(by_person),
            "by_ticket": r(by_ticket), "budgets": budgets, "entries": len(entries),
            "unpushed": sum(1 for e in entries if not e.get("pushed"))}
