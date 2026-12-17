#!/usr/bin/env python3
"""Company Brain — the shared second brain of a software house.

Run `python3 brain.py --help` for the commands. Standard library only (Python 3.8+).
The vault is found from --vault, $COMPANY_BRAIN_VAULT, a brain.yaml above the current folder,
or ~/.company-brain/config.json (written by `setup`).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from brainlib import vault as V  # noqa: E402
from brainlib.ops import BrainError  # noqa: E402


def _out(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


def _table(rows, headers):
    if not rows:
        print("(nothing)")
        return
    w = [len(h) for h in headers]
    srows = [[str(c) for c in r] for r in rows]
    for r in srows:
        for i, c in enumerate(r):
            w[i] = min(max(w[i], len(c)), 60)
    fmt = "  ".join("%%-%ds" % x for x in w)
    print(fmt % tuple(headers))
    print(fmt % tuple("-" * x for x in w))
    for r in srows:
        print(fmt % tuple(c if len(c) <= 60 else c[:59] + "…" for c in r))


def _vault(args, required=True):
    root = V.find_vault(getattr(args, "vault", None))
    if not root and required:
        raise BrainError("no vault found: pass --vault, run from inside the vault, or run `brain.py setup --vault PATH`")
    return V.Vault(root) if root else None


def _person(args):
    return getattr(args, "person", None) or V.load_user_config().get("person")


# ------------------------------------------------------------------ commands

def _need_templates():
    if not os.path.isdir(V.TEMPLATES):
        raise BrainError("this copy of brain.py has no templates (it is the vault's copy): run init/update with the "
                         "skill's own scripts/brain.py")


def cmd_init(a):
    from brainlib import ops
    _need_templates()
    root, changed = ops.init_vault(a.target, a.company, language=a.language, ticketing=a.ticketing, hosting=a.hosting,
                                   auto_push=not a.no_auto_push, access=a.access, site=a.site or "",
                                   key_pattern=a.key_pattern, git_init=a.git_init)
    print("Vault created: %s (%d files)" % (root, len(changed)))
    print("Next: %s \"%s\" setup --vault \"%s\" --person <your-id>" % (V.py_cmd(), os.path.join(root, "_system", "scripts", "brain.py"), root))


def cmd_update(a):
    from brainlib import ops
    _need_templates()
    v = _vault(a)
    changed = ops.update_vault(v)
    print("Updated %d system files in %s" % (len(changed), v.root))
    for c in changed:
        print("  " + c)


def cmd_setup(a):
    from brainlib import ops
    if a.show:
        _out(V.load_user_config())
        return
    root = a.vault and V.find_vault(a.vault)
    if a.vault and not root:
        raise BrainError("no brain.yaml in %s" % a.vault)
    cfg = ops.setup_machine(root or None, person=a.person, maps=a.map, worklog=None if a.worklog is None else a.worklog == "on")
    v = V.Vault(cfg["vault"]) if cfg.get("vault") else None
    print("Saved %s" % V.config_path())
    if v and cfg.get("person") and not v.person(cfg["person"]):
        print("Warning: %s has no card in people/ yet: create it with `brain.py new-person`." % cfg["person"])
    _out({k: cfg[k] for k in ("vault", "person", "repos") if k in cfg})


def cmd_status(a):
    v = _vault(a)
    if a.code:
        p = v.project(a.code)
        if not p:
            raise BrainError("project %s not found" % a.code)
        if a.json:
            from brainlib.ops import read_log
            _out({"status": p.fm, "log": read_log(v, p.id, limit=10)})
            return
        from brainlib.ops import read_log
        fm = p.fm
        labels = v.phase_labels()
        print("%s — %s" % (p.id, fm.get("name", "")))
        print("client %s · type %s · phase %s · health %s · PM %s · updated %s" % (
            fm.get("client"), fm.get("type"), labels.get(fm.get("phase"), fm.get("phase")), fm.get("health"),
            v.person_name(fm.get("pm")), fm.get("updated")))
        for k in ("summary", "next_step"):
            if fm.get(k):
                print("%s: %s" % (k, fm[k]))
        if fm.get("blockers"):
            print("blockers: " + "; ".join(str(b) for b in fm["blockers"]))
        for m in (fm.get("milestones") or []):
            if isinstance(m, dict):
                print("milestone: %s %s (%s)" % (m.get("name"), m.get("due") or "", m.get("status", "open")))
        team = [m for m in (fm.get("team") or []) if isinstance(m, dict)]
        if team:
            print("team: " + ", ".join("%s %s %g%%" % (m.get("person"), m.get("role") or "", float(m.get("pct") or 0)) for m in team))
        print("\nlog:")
        for l in read_log(v, p.id, limit=8):
            print("  " + l)
        return
    rows = []
    labels = v.phase_labels()
    for p in v.projects():
        rows.append([p.id, p.get("name", "")[:30], labels.get(p.get("phase"), p.get("phase")), p.get("health", ""),
                     p.get("pm", ""), p.get("updated", ""), p.get("next_step", "")])
    if a.json:
        _out([p.fm for p in v.projects()])
        return
    _table(rows, ["code", "name", "phase", "health", "pm", "updated", "next step"])


def cmd_log(a):
    from brainlib import ops
    v = _vault(a)
    print(ops.add_log(v, a.code, a.text, ticket=a.ticket, person=_person(a), date=a.date))


def cmd_new_project(a):
    from brainlib import ops, digest
    v = _vault(a)
    team = []
    for t in a.team or []:
        parts = t.split(":")
        team.append({"person": V.slugify(parts[0]), "role": parts[1] if len(parts) > 1 else "",
                     "pct": int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 50, "from": V.today()})
    path, warnings = ops.new_project(v, a.name, client=a.client, ptype=a.type, pm=a.pm, code=a.code, phase=a.phase,
                                     person=_person(a), team=team or None, repos=a.repo, project_key=a.key or "")
    digest.run(v)
    for w in warnings:
        print("Warning: " + w)
    print("Created %s" % v.rel(path))


def cmd_new_person(a):
    from brainlib import ops, digest
    v = _vault(a)
    path = ops.new_person(v, a.name, role=a.role or "", areas=(a.areas or "").split(","), seniority=a.seniority,
                          pid=a.id, skills=ops.parse_skills(a.skills) if a.skills else None, capacity=a.capacity,
                          can_pm=True if a.can_pm else None, ticketing_user=a.ticketing_user or "", git_user=a.git_user or "")
    digest.run(v)
    print("Created %s" % v.rel(path))


def cmd_new_client(a):
    from brainlib import ops, digest
    v = _vault(a)
    path = ops.new_client(v, a.name, cid=a.id, sector=a.sector or "", country=a.country or "", status=a.status, force=a.force)
    digest.run(v)
    print("Created %s" % v.rel(path))


def cmd_decision(a):
    from brainlib import ops
    v = _vault(a)
    print("Created %s" % v.rel(ops.new_decision(v, a.code, a.title, person=_person(a))))


def cmd_import(a):
    from brainlib import ops, digest
    v = _vault(a)
    created, skipped = ops.import_csv(v, a.kind, a.file)
    digest.run(v)
    print("Created %d, skipped %d" % (len(created), len(skipped)))
    for s in skipped:
        print("  skipped " + s)


def cmd_digest(a):
    from brainlib import digest
    v = _vault(a)
    changed = digest.run(v)
    print("Digest: %d file(s) changed" % len(changed))
    for c in changed:
        print("  " + c)


def cmd_health(a):
    from brainlib import health
    v = _vault(a)
    issues = health.check(v)
    if a.errors_only:
        issues = [i for i in issues if i["level"] == "error"]
    if a.json:
        _out(issues)
        return
    if not issues:
        print("All good.")
        return
    for i in issues:
        print("[%s] %s — %s%s" % (i["level"], i["where"], i["message"], ("  → " + i["fix"]) if i["fix"] else ""))
    print("\n%d error(s), %d warning(s)" % (sum(1 for i in issues if i["level"] == "error"),
                                          sum(1 for i in issues if i["level"] == "warn")))
    if any(i["level"] == "error" for i in issues):
        sys.exit(1)


def _extra(items):
    out = {}
    for it in items or []:
        if "=" in it:
            k, val = it.split("=", 1)
            out[V.slugify(k)] = float(val)
    return out


def cmd_staffing(a):
    from brainlib import staffing, ops
    v = _vault(a)
    if a.action == "load":
        rows = staffing.load(v, a.on, _extra(a.extra_load))
        if a.json:
            _out(rows)
            return
        _table([[r["person"], r["role"][:24], "%g%%" % r["declared_pct"], "%gh" % r["measured_h_week"],
                 "%g%%" % r["effective_pct"] + (" !" if r["overloaded"] else ""), "away" if r["unavailable"] else "%gh" % r["free_h_week"],
                 ", ".join("%s %g%%" % (x["project"], x["pct"]) for x in r["projects"])] for r in rows],
               ["person", "role", "declared", "measured/wk", "load", "free/wk", "projects"])
    elif a.action == "suggest":
        req = ops.parse_skills(a.skills or "")
        res = staffing.suggest(v, req, hours=a.hours, project=a.project, on=a.on, extra_load=_extra(a.extra_load),
                               include_all=a.all, limit=a.limit)
        if a.json:
            _out(res)
            return
        _table([[r["person"], "%.2f" % r["score"], r["skills"], r["availability"], r["experience"], "; ".join(r["reasons"])]
                for r in res], ["person", "score", "skills", "avail", "exp", "why"])
    elif a.action == "who-knows":
        res = staffing.who_knows(v, a.skill, min_level=a.min_level)
        if a.json:
            _out(res)
            return
        _table([[r["person"], r["name"], "%g" % r["level"], "%g" % r["declared"], "+%g" % r["evidence"]] for r in res],
               ["person", "name", "level", "declared", "evidence"])


def cmd_lesson(a):
    from brainlib import lessons
    v = _vault(a)
    if a.action == "add":
        lid, path = lessons.add(v, a.title, author=a.author or _person(a), project=a.project, ptype=a.type,
                                tags=[x for x in (a.tags or "").split(",") if x], skills=[x for x in (a.skills or "").split(",") if x],
                                evidence=[x for x in (a.evidence or "").split(",") if x], do=a.do, when=a.when, why=a.why)
        print("Created %s (%s, scope candidate). Fill When/Do/Why/Example in the file." % (v.rel(path), lid))
    elif a.action == "list":
        ls = lessons.listing(v, scope=a.scope, project=a.project, author=a.author)
        if a.json:
            _out([dict(l.fm, path=v.rel(l.path), do=lessons.summary(l)) for l in ls])
            return
        _table([[l.id, l.get("scope"), l.get("author"), l.get("project") or "", l.get("type") or "", l.get("title")] for l in ls],
               ["id", "scope", "author", "project", "type", "title"])
    elif a.action == "promote":
        l, note = lessons.promote(v, a.id, a.to, by=a.by or _person(a))
        if note:
            print("Note: " + note)
        print("%s → %s" % (l.id, a.to))
    elif a.action == "for":
        res = lessons.for_context(v, a.project, limit=a.limit)
        if a.json:
            _out(res)
            return
        for i, x in enumerate(res, 1):
            print("%d. %s%s [%s%s]" % (i, x["title"], (" — " + x["do"]) if x["do"] else "", x["scope"],
                                       (", " + x["author"]) if x["author"] else ""))


def cmd_handover(a):
    from brainlib import handover
    v = _vault(a)
    path, warnings = handover.handover(v, a.code, a.to, date=a.date, by=_person(a))
    for w in warnings:
        print("Warning: " + w)
    print("Created %s — complete the sections marked for the AI." % v.rel(path))


def _print_draft(d):
    print("Worklog draft %s · %s · %s" % (d["date"], d.get("person", ""), d.get("status")))
    _table([[e["n"], e["project"], e.get("ticket") or "—", "%dm" % e["minutes"], e.get("source"), e.get("note", "")]
            for e in d.get("entries", [])], ["n", "project", "ticket", "time", "source", "note"])
    tot = sum(e["minutes"] for e in d.get("entries", []))
    print("Total: %dh %02dm" % (tot // 60, tot % 60))


def cmd_worklog(a):
    from brainlib import worklog, ticketing
    v = _vault(a)
    if a.action == "collect":
        written = worklog.collect(v, transcript=a.transcript, days=a.days, codex=not a.no_codex, claude=not a.no_claude)
        print("Collected %d session(s)" % len(written))
    elif a.action == "draft":
        if a.set or a.drop:
            d = worklog.edit_draft(v, a.date or V.today(), a.set or a.drop, minutes=a.minutes, note=a.note,
                                   ticket=a.ticket, drop=bool(a.drop))
        else:
            d = worklog.draft(v, a.date)
        _out(d) if a.json else _print_draft(d)
    elif a.action == "add":
        if not a.minutes:
            raise BrainError("--minutes is required")
        d = worklog.add_manual(v, a.project or "internal", a.minutes, a.note or "", ticket=a.ticket, date=a.date)
        _print_draft(d)
    elif a.action == "confirm":
        new, path = worklog.confirm(v, a.date, force=a.force)
        print("Confirmed %d entr%s → %s" % (len(new), "y" if len(new) == 1 else "ies", v.rel(path)))
    elif a.action == "push":
        date = a.date or V.today()
        plan, internal = worklog.push_plan(v, date)
        t = v.ticketing()
        if internal:
            print("Internal (no ticket, not pushed): " + ", ".join("%s %dm" % (e["project"], e["minutes"]) for e in internal))
        if not plan:
            print("Nothing to push for %s." % date)
            return
        if str(t.get("access")) == "rest" and str(t.get("provider")) in ticketing.REST_PROVIDERS:
            accepted, errors, shown = ticketing.push(v, plan, dry_run=a.dry_run)
            if a.dry_run:
                _out(shown)
                return
            n = worklog.mark_pushed(v, date, ids=accepted)
            print("Pushed %d entr%s." % (n, "y" if n == 1 else "ies"))
            for e in errors:
                print("Error: " + e)
            if errors:
                sys.exit(1)
        else:
            print("Provider %s via %s: execute this plan with its `add_worklog` operation "
                  "(_system/guides/ticketing/%s.md), then run `brain.py worklog mark-pushed --date %s --ids <ids>`:"
                  % (t.get("provider"), t.get("access"), t.get("provider"), date))
            _out(plan)
    elif a.action == "mark-pushed":
        n = worklog.mark_pushed(v, a.date or V.today(), ids=(a.ids or "").split(",") if a.ids else None, all_entries=a.all)
        print("Marked %d entr%s as pushed." % (n, "y" if n == 1 else "ies"))
    elif a.action == "pending":
        unconfirmed, unpushed = worklog.pending(v)
        _out({"unconfirmed": unconfirmed, "unpushed": unpushed})


def cmd_report(a):
    from brainlib import worklog
    v = _vault(a)
    r = worklog.report(v, month=a.month, project=a.project, person=a.person_filter)
    if a.json:
        _out(r)
        return
    print("Confirmed hours %s: %g (%d entries, %d not pushed)" % (r["month"], r["total_hours"], r["entries"], r["unpushed"]))
    print("\nBy project:")
    _table([[k, "%g" % h, ("%g%% of %g budget" % (r["budgets"][k]["pct"], r["budgets"][k]["budget"])) if k in r["budgets"] else ""]
            for k, h in r["by_project"].items()], ["project", "hours", "budget (all time)"])
    print("\nBy person:")
    _table([[k, "%g" % h] for k, h in r["by_person"].items()], ["person", "hours"])


def cmd_dashboard(a):
    from brainlib import dashboard
    v = _vault(a)
    path = dashboard.write(v, out=a.out, month=a.month)
    print("Dashboard: %s" % path)
    if a.open:
        import pathlib
        import webbrowser
        webbrowser.open(pathlib.Path(os.path.abspath(path)).as_uri())


def cmd_context(a):
    from brainlib import hooks
    v = _vault(a)
    print(hooks.context_text(v, V.load_user_config(), a.cwd or os.getcwd()) or "(no context for this folder)")


def cmd_hook(a):
    from brainlib import hooks
    sys.exit(hooks.run(a.event))


def cmd_version(a):
    print("company-brain %s" % V.VERSION)


# ------------------------------------------------------------------ parser

def build_parser():
    ap = argparse.ArgumentParser(prog="brain.py", description="Company Brain: the shared second brain of a software house.")
    ap.add_argument("--vault", help="path of the vault (default: found automatically)")
    sub = ap.add_subparsers(dest="cmd")

    def add(name, fn, help_):
        p = sub.add_parser(name, help=help_)
        p.set_defaults(fn=fn)
        p.add_argument("--vault", help=argparse.SUPPRESS, default=argparse.SUPPRESS)
        return p

    p = add("init", cmd_init, "create a new vault from the skill templates")
    p.add_argument("target")
    p.add_argument("--company", required=True)
    p.add_argument("--language", default="en", choices=sorted(V.LANGUAGES))
    p.add_argument("--ticketing", default="none", choices=["jira", "linear", "github", "gitlab", "azure-devops", "youtrack", "custom", "none"])
    p.add_argument("--access", choices=["mcp", "rest", "cli", "none"])
    p.add_argument("--site")
    p.add_argument("--key-pattern")
    p.add_argument("--hosting", default="git", choices=["git", "nas", "gcp-mcp"])
    p.add_argument("--no-auto-push", action="store_true")
    p.add_argument("--git-init", action="store_true")

    add("update", cmd_update, "refresh system files (instructions, guides, templates, scripts) from the skill")

    p = add("setup", cmd_setup, "configure this machine: vault path, who you are, repo folders")
    p.add_argument("--person")
    p.add_argument("--map", action="append", help="PATH=CODE: a code folder that belongs to a project")
    p.add_argument("--worklog", choices=["on", "off"])
    p.add_argument("--show", action="store_true")

    p = add("status", cmd_status, "portfolio, or one project's status")
    p.add_argument("code", nargs="?")
    p.add_argument("--json", action="store_true")

    p = add("log", cmd_log, "add a line to a project's log")
    p.add_argument("code")
    p.add_argument("text")
    p.add_argument("--ticket")
    p.add_argument("--person")
    p.add_argument("--date")

    p = add("new-project", cmd_new_project, "create a project")
    p.add_argument("name")
    p.add_argument("--client", default="internal")
    p.add_argument("--type", default="")
    p.add_argument("--pm", default="")
    p.add_argument("--code")
    p.add_argument("--phase")
    p.add_argument("--repo", action="append")
    p.add_argument("--key", help="ticketing project key")
    p.add_argument("--team", action="append", help="person:role:pct")
    p.add_argument("--person")

    p = add("new-person", cmd_new_person, "create an employee card")
    p.add_argument("name")
    p.add_argument("--role")
    p.add_argument("--areas")
    p.add_argument("--seniority", default="mid", choices=["junior", "mid", "senior", "lead"])
    p.add_argument("--skills", help="python:4,react:3")
    p.add_argument("--capacity", type=int)
    p.add_argument("--can-pm", action="store_true")
    p.add_argument("--id")
    p.add_argument("--ticketing-user")
    p.add_argument("--git-user")

    p = add("new-client", cmd_new_client, "create a client card")
    p.add_argument("name")
    p.add_argument("--id")
    p.add_argument("--sector")
    p.add_argument("--country")
    p.add_argument("--status", default="active", choices=["prospect", "active", "paused", "former"])
    p.add_argument("--force", action="store_true")

    p = add("decision", cmd_decision, "create an ADR in a project")
    p.add_argument("code")
    p.add_argument("title")
    p.add_argument("--person")

    p = add("import", cmd_import, "import people, clients or projects from a CSV file")
    p.add_argument("kind", choices=["people", "clients", "projects"])
    p.add_argument("file")

    add("digest", cmd_digest, "regenerate portfolio, roster, skills matrix, client index, lesson blocks")

    p = add("health", cmd_health, "check what is stale or inconsistent (read only)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--errors-only", action="store_true")

    p = add("staffing", cmd_staffing, "workload and staffing suggestions")
    p.add_argument("action", choices=["load", "suggest", "who-knows"])
    p.add_argument("skill", nargs="?")
    p.add_argument("--skills", help="kubernetes:3,terraform:2")
    p.add_argument("--hours", type=float)
    p.add_argument("--project")
    p.add_argument("--on", help="date (default today)")
    p.add_argument("--extra-load", action="append", help="person=hours of open tickets")
    p.add_argument("--min-level", type=float, default=1)
    p.add_argument("--all", action="store_true")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--json", action="store_true")

    p = add("lesson", cmd_lesson, "record, list and promote lessons")
    p.add_argument("action", choices=["add", "list", "promote", "for"])
    p.add_argument("title", nargs="?")
    p.add_argument("--id")
    p.add_argument("--to", choices=["candidate", "project", "playbook", "company", "archived"])
    p.add_argument("--by")
    p.add_argument("--author")
    p.add_argument("--project")
    p.add_argument("--type")
    p.add_argument("--tags")
    p.add_argument("--skills")
    p.add_argument("--evidence")
    p.add_argument("--when")
    p.add_argument("--do")
    p.add_argument("--why")
    p.add_argument("--scope")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--json", action="store_true")
    p.add_argument("--person")

    p = add("handover", cmd_handover, "change the PM of a project and write the handover note")
    p.add_argument("code")
    p.add_argument("--to", required=True)
    p.add_argument("--date")
    p.add_argument("--person")

    p = add("worklog", cmd_worklog, "collect, review, confirm and push hours")
    p.add_argument("action", choices=["collect", "draft", "add", "confirm", "push", "mark-pushed", "pending"])
    p.add_argument("--date")
    p.add_argument("--project")
    p.add_argument("--ticket")
    p.add_argument("--minutes", type=int)
    p.add_argument("--note")
    p.add_argument("--set", type=int, help="draft: entry number to change")
    p.add_argument("--drop", type=int, help="draft: entry number to remove")
    p.add_argument("--ids")
    p.add_argument("--all", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--transcript")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--no-codex", action="store_true")
    p.add_argument("--no-claude", action="store_true")
    p.add_argument("--json", action="store_true")

    p = add("report", cmd_report, "confirmed hours by project and person")
    p.add_argument("--month")
    p.add_argument("--project")
    p.add_argument("--person", dest="person_filter")
    p.add_argument("--json", action="store_true")

    p = add("dashboard", cmd_dashboard, "write the HTML dashboard")
    p.add_argument("--out")
    p.add_argument("--month")
    p.add_argument("--open", action="store_true")

    p = add("context", cmd_context, "print the session context for a folder (what the hook gives the AI)")
    p.add_argument("--cwd")

    p = add("hook", cmd_hook, argparse.SUPPRESS)
    p.add_argument("event", choices=["session-start", "pre-tool", "stop", "session-end"])

    add("version", cmd_version, "print the version")
    return ap


def _utf8_stdio():
    """Windows consoles and pipes default to a legacy code page: always speak UTF-8."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    _utf8_stdio()
    ap = build_parser()
    a = ap.parse_args(argv)
    if not getattr(a, "fn", None):
        ap.print_help()
        return 0
    if a.cmd == "lesson":
        if a.action == "add" and not a.title:
            ap.error("lesson add needs a title")
        if a.action == "promote":
            a.id = a.id or a.title
            if not a.id or not a.to:
                ap.error("lesson promote needs an id and --to")
    if a.cmd == "staffing" and a.action == "who-knows" and not a.skill:
        ap.error("staffing who-knows needs a skill")
    try:
        a.fn(a)
    except BrainError as e:
        print("Error: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
