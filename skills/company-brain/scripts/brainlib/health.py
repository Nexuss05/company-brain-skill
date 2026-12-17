"""Read-only consistency checks. Never fixes anything: says what to fix and how."""
import os
import re

from . import staffing
from .vault import SKIP_DIRS, days_between, parse_date, read_text, today

ERROR, WARN = "error", "warn"


def _md_files(v):
    for base, dirs, files in os.walk(v.root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".") and
                   os.path.relpath(os.path.join(base, d), v.root).replace(os.sep, "/") not in ("_system",)]
        for f in files:
            if f.endswith(".md"):
                yield os.path.join(base, f)


def check(v):
    issues = []

    def add(level, where, msg, fix=""):
        issues.append({"level": level, "where": where, "message": msg, "fix": fix})

    on = today()
    phases = v.all_phases()
    stale_days = int(v.cfg.get("stale_status_days") or 14)
    people_ids = {p.id.lower() for p in v.people()}
    active_people = {p.id.lower() for p in v.people(active_only=True)}
    client_ids = {c.id.lower() for c in v.clients()}
    types = set(v.project_types())

    if not v.cfg:
        add(ERROR, "brain.yaml", "missing or unreadable", "restore it from Git or re-run the skill's init")
    if not v.admins():
        add(WARN, "brain.yaml", "no admins: anyone's AI can change protected files",
            "add person ids to `admins`")
    t = v.ticketing()
    prov = str(t.get("provider", "none"))
    if prov not in ("jira", "linear", "github", "gitlab", "azure-devops", "youtrack", "custom", "none"):
        add(ERROR, "integrations/ticketing.yaml", "unknown provider %s" % prov)
    if str(t.get("access")) == "rest" and prov == "custom" and not (t.get("rest") or {}).get("endpoint"):
        add(ERROR, "integrations/ticketing.yaml", "custom REST provider without rest.endpoint")

    # projects
    for p in v.projects():
        where = v.rel(p.path)
        fm = p.fm
        if fm.get("_yaml_error"):
            add(ERROR, where, "front matter is not valid YAML", "fix the lines between the two ---")
            continue
        ph = str(fm.get("phase", ""))
        if ph not in phases:
            add(ERROR, where, "phase '%s' is not in company/phases.yaml" % ph, "use one of: " + ", ".join(phases))
        if os.path.basename(os.path.dirname(p.path)) != str(fm.get("code", "")):
            add(WARN, where, "code '%s' differs from the folder name" % fm.get("code"))
        active = ph not in ("closed", "on-hold")
        pm = str(fm.get("pm") or "")
        if active and (not pm or pm == "TBD"):
            add(WARN, where, "no PM", "brain.py handover %s --to <person>" % p.id)
        elif pm and pm != "TBD" and pm.lower() not in people_ids:
            add(ERROR, where, "PM '%s' has no card in people/" % pm, "create it with brain.py new-person")
        cl = str(fm.get("client") or "")
        if cl and cl not in ("internal", "TBD") and cl.lower() not in client_ids:
            add(ERROR, where, "client '%s' has no card in clients/" % cl, "brain.py new-client")
        if types and fm.get("type") and fm.get("type") not in types and fm.get("type") != "TBD":
            add(WARN, where, "type '%s' is not in project_types" % fm.get("type"))
        for m in (fm.get("team") or []):
            if not isinstance(m, dict) or not m.get("person"):
                add(ERROR, where, "team entry without person: %s" % m, "- {person: id, role: x, pct: 50}")
                continue
            if str(m["person"]).lower() not in people_ids:
                add(ERROR, where, "team member '%s' has no card" % m["person"])
            elif active and str(m["person"]).lower() not in active_people and staffing._active_on(m, on):
                add(WARN, where, "team member '%s' is not active any more" % m["person"], "set `until:` on the entry")
            try:
                float(m.get("pct") or 0)
            except (TypeError, ValueError):
                add(ERROR, where, "pct of %s is not a number" % m["person"])
        if active:
            age = days_between(fm.get("updated"), on)
            if age is None:
                add(WARN, where, "`updated` missing or not a date")
            elif age > stale_days:
                add(WARN, where, "STATUS not updated for %d days" % age, "ask the PM where the project is")
            if not str(fm.get("next_step") or "").strip():
                add(WARN, where, "no next_step")
            for m in (fm.get("milestones") or []):
                if isinstance(m, dict) and str(m.get("status", "open")) not in ("done",) and m.get("due") and str(m["due"]) < on:
                    add(WARN, where, "milestone '%s' overdue (%s)" % (m.get("name"), m.get("due")))
            if fm.get("target_date") and str(fm["target_date"]) < on and ph not in ("maintenance",):
                add(WARN, where, "target_date %s is past" % fm["target_date"])
            if prov != "none" and not (fm.get("ticketing") or {}).get("project_key"):
                add(WARN, where, "no ticketing.project_key", "set it so tickets and hours connect")
            if not fm.get("repos"):
                add(WARN, where, "no repos: hooks cannot recognise this project from a code folder")
        if fm.get("health") not in ("green", "yellow", "red"):
            add(WARN, where, "health should be green, yellow or red")
        if not os.path.exists(os.path.join(os.path.dirname(p.path), "LOG.md")):
            add(WARN, where, "LOG.md missing")

    # people
    load_rows = {r["person"]: r for r in staffing.load(v, on)}
    for person in v.people():
        where = v.rel(person.path)
        if person.fm.get("_yaml_error"):
            add(ERROR, where, "front matter is not valid YAML")
            continue
        sk = person.get("skills") or {}
        if not isinstance(sk, dict):
            add(ERROR, where, "skills must be a map {skill: level}")
        else:
            for k, lv in sk.items():
                if not isinstance(lv, (int, float)) or not 1 <= lv <= 5:
                    add(ERROR, where, "skill %s has level %r (must be 1-5)" % (k, lv))
            if person.get("active", True) and not sk:
                add(WARN, where, "no skills declared", "ask the person to fill their skills")
        r = load_rows.get(person.id.lower())
        if r and r["overloaded"]:
            add(WARN, where, "loaded at %g%% (declared %g%%, measured %g%%)" % (r["effective_pct"], r["declared_pct"], r["measured_pct"]),
                "rebalance team pct in the projects")
        for forbidden in ("salary", "stipendio", "iban", "ral", "health", "salute", "codice_fiscale", "tax_id", "address", "indirizzo"):
            if forbidden in {str(k).lower() for k in person.fm.keys()}:
                add(ERROR, where, "sensitive field '%s' in a people card" % forbidden, "remove it: the vault is readable by everyone")

    # lessons
    for l in v.lessons():
        where = v.rel(l.path)
        if str(l.get("scope")) not in ("candidate", "project", "playbook", "company", "archived"):
            add(ERROR, where, "unknown scope %s" % l.get("scope"))
        if l.get("author") and str(l.get("author")).lower() not in people_ids:
            add(WARN, where, "author '%s' has no card" % l.get("author"))
        if str(l.get("scope")) == "candidate":
            age = days_between(l.get("created"), on)
            if age is not None and age > 30:
                add(WARN, where, "candidate for %d days" % age, "promote or archive it")

    # worklog
    for e in v.worklog_entries():
        if e.get("project") and not v.project(e["project"]) and e["project"] not in ("internal",):
            add(WARN, "worklog/%s" % str(e.get("date", ""))[:7], "entry for unknown project %s" % e.get("project"))
            break

    # placeholders, secrets and broken links
    names = set()
    for f in _md_files(v):
        names.add(os.path.splitext(os.path.basename(f))[0].lower())
    secret = re.compile(r"(?i)(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}|"
                        r"AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|xox[bp]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
    for f in _md_files(v):
        rel = v.rel(f)
        try:
            text = read_text(f)
        except (OSError, UnicodeDecodeError):
            continue
        if "{{" in text and not rel.startswith("_system/"):
            add(WARN, rel, "unfilled {{placeholders}}")
        if secret.search(text):
            add(ERROR, rel, "looks like a secret (key, token or password)", "remove it and rotate the secret")
        for m in re.finditer(r"\[\[([^\]|#]+)", text):
            target = m.group(1).strip()
            base = os.path.basename(target).lower()
            if base and base not in names and base not in people_ids and base not in client_ids \
                    and base.upper() not in {p.id for p in v.projects()} and base not in ("tbd", "internal", "log", "status"):
                add(WARN, rel, "link [[%s]] points to nothing" % target)
                break
    order = {ERROR: 0, WARN: 1}
    issues.sort(key=lambda i: (order[i["level"]], i["where"]))
    return issues
