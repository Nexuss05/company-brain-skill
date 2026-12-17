"""Claude Code hooks. They never block the agent by accident: every error is logged and swallowed.

session-start  context for the AI (person, project of this folder, next step, practices, pending worklog)
pre-tool       blocks edits to protected vault files for non-admins
stop           collects the worklog of this session (at most every 5 minutes)
session-end    collects the worklog, refreshes digests and commits/pushes the vault if configured
"""
import datetime
import io
import json
import os
import sys
import time
import traceback

from .vault import Vault, days_between, find_vault, git_branch, is_under, load_user_config, py_cmd, shell_quote, state_dir, today


def _log_error(event):
    try:
        d = state_dir()
        if not os.path.isdir(d):
            os.makedirs(d)
        with io.open(os.path.join(d, "hooks.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n%s\n" % (datetime.datetime.now().isoformat(), event, traceback.format_exc()))
    except OSError:
        pass


def _stdin():
    try:
        raw = sys.stdin.read() if not sys.stdin.isatty() else ""
        return json.loads(raw) if raw.strip() else {}
    except (ValueError, OSError):
        return {}


def _vault():
    cfg = load_user_config()
    root = find_vault(cfg.get("vault")) if cfg.get("vault") else find_vault()
    return (Vault(root) if root else None), cfg


def _emit(event, text):
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}, ensure_ascii=False))


# ------------------------------------------------------------------ session start

def context_text(v, cfg, cwd):
    from . import lessons, worklog, gitsync
    from .ops import read_log
    lines = []
    person = v.person(cfg.get("person")) if cfg.get("person") else None
    who = ("%s (%s)" % (person.get("name"), person.get("role") or person.id)) if person else (
        "unknown — ask their name once, then suggest `brain.py setup --person <id>`")
    script = os.path.join(v.root, "_system", "scripts", "brain.py")
    p = v.project_for_path(cwd, cfg) if cwd else None
    in_vault = bool(cwd) and is_under(cwd, v.root)
    show_outside = bool((v.cfg.get("context") or {}).get("show_outside_projects"))
    reminders = []
    if cfg.get("person") and worklog.enabled(v):
        unconfirmed, unpushed = worklog.pending(v)
        if unconfirmed:
            reminders.append("Worklog drafts to confirm: %s. Early in the conversation, show the draft "
                             "(`brain.py worklog draft --date D`), let the person correct it, then `worklog confirm`." % ", ".join(unconfirmed))
        if unpushed:
            reminders.append("Confirmed worklog not yet pushed to ticketing: %s (`brain.py worklog push --date D`)." % ", ".join(unpushed))
    sp = gitsync.problem()
    if sp:
        reminders.append("Vault sync problem: %s. Tell the person; resolve with git in %s." % (sp, v.root))
    if not p and not in_vault and not show_outside:
        if reminders:
            return "[Company Brain · %s] You: %s.\n%s" % (v.company, who, "\n".join(reminders))
        return ""
    lines.append("[Company Brain · %s] Vault: %s · You: %s · Today: %s · Language: %s" % (
        v.company, v.root, who, today(), v.language))
    if p:
        labels = v.phase_labels()
        pm = v.person_name(p.get("pm"))
        age = days_between(p.get("updated"), today())
        stale = int(v.cfg.get("stale_status_days") or 14)
        lines.append("Project of this folder: %s «%s» · client %s · type %s · phase %s · health %s · PM %s · STATUS updated %s%s" % (
            p.id, p.get("name", ""), p.get("client", ""), p.get("type", ""), labels.get(p.get("phase"), p.get("phase")),
            p.get("health", ""), pm, p.get("updated", "?"), " (STALE: ask what changed)" if age is not None and age > stale else ""))
        if p.get("summary"):
            lines.append("Summary: %s" % p.get("summary"))
        if p.get("next_step"):
            lines.append("Next step: %s" % p.get("next_step"))
        if p.get("blockers"):
            lines.append("Blockers: %s" % "; ".join(str(b) for b in p.get("blockers")))
        branch = git_branch(cwd) if cwd else None
        key = v.ticket_from_branch(branch) if branch else None
        if key:
            lines.append("Ticket from branch %s: %s" % (branch, key))
        recent = read_log(v, p.id, limit=3)
        if recent:
            lines.append("Last log lines:\n" + "\n".join(recent))
        limit = int((v.cfg.get("context") or {}).get("practices") or 5)
        prs = lessons.for_context(v, p.id, limit=limit)
        if prs:
            out = []
            for i, x in enumerate(prs, 1):
                who_l = v.person_name(x["author"]) if x["author"] else ""
                meta = ", ".join(s for s in (who_l, x["scope"] if x["scope"] != "playbook-starter" else "playbook", x["id"]) if s)
                out.append("%d. %s%s (%s)" % (i, x["title"], (" — " + x["do"]) if x["do"] else "", meta))
            lines.append("Team practices for this project (mention the 2-3 that fit the task, with the author):\n" + "\n".join(out))
        lines.append("Project files: %s/STATUS.md, LOG.md. Keep them current: on news, update STATUS and run "
                     "`%s %s log %s \"…\"`." % (os.path.relpath(os.path.dirname(p.path), v.root), py_cmd(), shell_quote(script), p.id))
    lines += reminders
    lines.append("Rules: read %s before changing the vault; overview in projects/_portfolio.md and people/_roster.md; "
                 "commands: `%s %s --help`." % (os.path.join(v.root, "CLAUDE.md"), py_cmd(), shell_quote(script)))
    return "\n".join(lines)


def session_start(data):
    v, cfg = _vault()
    if not v:
        return
    from . import gitsync
    sync = v.cfg.get("sync") or {}
    if str(v.cfg.get("hosting", "git")) in ("git", "gcp-mcp") and sync.get("auto_pull", True) and gitsync.is_repo(v.root):
        gitsync.pull(v.root, timeout=15)
        v.invalidate()
    _emit("SessionStart", context_text(v, cfg, data.get("cwd") or os.getcwd()))


# ------------------------------------------------------------------ guard

def _protected(v, path):
    rel = os.path.relpath(path, v.root).replace(os.sep, "/")
    if os.name == "nt":
        rel = rel.lower()
    for pat in v.protected():
        pat = pat.strip()
        if not pat:
            continue
        if os.name == "nt":
            pat = pat.lower()
        if pat.endswith("/") and (rel + "/").startswith(pat):
            return True
        if rel == pat:
            return True
    return False


def pre_tool(data):
    inp = data.get("tool_input") or {}
    path = inp.get("file_path") or inp.get("notebook_path") or inp.get("path")
    if not path:
        return
    v, cfg = _vault()
    if not v:
        return
    full = os.path.abspath(path if os.path.isabs(path) else os.path.join(data.get("cwd") or os.getcwd(), path))
    if not is_under(full, v.root):
        return
    if not _protected(v, full):
        return
    admins = [a.lower() for a in v.admins()]
    person = str(cfg.get("person") or "").lower()
    if not admins or person in admins:
        return
    reason = ("%s is a protected file of the company brain: only admins (%s) change it. Do not edit it; instead "
              "propose the change as a lesson (`brain.py lesson add`) or a pull request, and tell the person." % (
                  os.path.relpath(full, v.root), ", ".join(admins)))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


# ------------------------------------------------------------------ worklog collection

def _hook_state(update=None):
    p = os.path.join(state_dir(), "hook-state.json")
    try:
        with io.open(p, "r", encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {}
    if update:
        st.update(update)
        # keep the file small
        if len(st) > 200:
            for k in sorted(st, key=lambda k: st[k])[: len(st) - 200]:
                st.pop(k, None)
        d = os.path.dirname(p)
        if not os.path.isdir(d):
            os.makedirs(d)
        with io.open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(st, f)
        os.replace(p + ".tmp", p)
    return st


def _collect(v, cfg, data, force=False):
    from . import worklog
    tp = data.get("transcript_path")
    if not tp or not os.path.isfile(tp) or not cfg.get("person") or not worklog.enabled(v):
        return
    sid = data.get("session_id") or os.path.basename(tp)
    st = _hook_state()
    if not force and time.time() - float(st.get(sid, 0)) < 300:
        return
    worklog.collect(v, transcript=tp)
    _hook_state({sid: time.time()})


def stop(data):
    v, cfg = _vault()
    if v:
        _collect(v, cfg, data)


def session_end(data):
    v, cfg = _vault()
    if not v:
        return
    _collect(v, cfg, data, force=True)
    from . import gitsync, digest
    sync = v.cfg.get("sync") or {}
    if str(v.cfg.get("hosting", "git")) not in ("git", "gcp-mcp") or not gitsync.is_repo(v.root):
        return
    if gitsync.dirty(v.root, ["people", "projects", "clients", "lessons"]):
        digest.run(v)
    if sync.get("auto_commit", True) and gitsync.dirty(v.root):
        person = cfg.get("person") or "unknown"
        if gitsync.commit(v.root, "brain: %s · %s" % (person, today())) and sync.get("auto_push", False):
            gitsync.push(v.root)


HANDLERS = {"session-start": session_start, "pre-tool": pre_tool, "stop": stop, "session-end": session_end}


def run(event):
    data = _stdin()
    try:
        fn = HANDLERS.get(event)
        if fn:
            fn(data)
    except Exception:  # noqa: a hook must never break the session
        _log_error(event)
    return 0
