"""PM change: update pm/pm_history and write a pre-filled handover note."""
import datetime
import os

from . import digest
from .ops import BrainError, add_log, read_log, render_note
from .vault import load_user_config, parse_date, read_note, slugify, today, update_frontmatter, write_text


def _hours(v, code):
    total = sum(float(e.get("minutes") or 0) for e in v.worklog_entries(project=code)) / 60.0
    return round(total, 1)


LBL = {
    "en": {"phase": "Phase / health", "summary": "Summary", "next": "Next step", "blockers": "Blockers", "none": "none",
           "client": "Client / type", "dates": "Dates", "start": "start", "target": "target", "ms": "Milestones",
           "team": "Team", "hours": "Confirmed hours", "of": "of %s budgeted", "tk": "Ticketing", "repos": "Repos"},
    "it": {"phase": "Fase / salute", "summary": "Sintesi", "next": "Prossimo passo", "blockers": "Blocchi", "none": "nessuno",
           "client": "Cliente / tipo", "dates": "Date", "start": "inizio", "target": "obiettivo", "ms": "Milestone",
           "team": "Team", "hours": "Ore confermate", "of": "su %s previste", "tk": "Ticketing", "repos": "Repo"},
}


def snapshot(v, p):
    labels = v.phase_labels()
    L = LBL.get(v.language, LBL["en"])
    lines = [
        "- **%s:** %s · %s" % (L["phase"], labels.get(p.get("phase"), p.get("phase")), p.get("health", "")),
        "- **%s:** %s" % (L["summary"], p.get("summary") or "TBD"),
        "- **%s:** %s" % (L["next"], p.get("next_step") or "TBD"),
        "- **%s:** %s" % (L["blockers"], "; ".join(str(b) for b in (p.get("blockers") or [])) or L["none"]),
        "- **%s:** %s · %s" % (L["client"], p.get("client", ""), p.get("type", "")),
        "- **%s:** %s %s · %s %s" % (L["dates"], L["start"], p.get("start") or "TBD", L["target"], p.get("target_date") or "TBD"),
    ]
    ms = [m for m in (p.get("milestones") or []) if isinstance(m, dict)]
    if ms:
        lines.append("- **%s:** " % L["ms"] + "; ".join("%s %s (%s)" % (m.get("name"), m.get("due") or "", m.get("status", "open")) for m in ms))
    team = [m for m in (p.get("team") or []) if isinstance(m, dict)]
    if team:
        lines.append("- **%s:** " % L["team"] + ", ".join("[[%s]] %s %g%%" % (m.get("person"), m.get("role") or "", float(m.get("pct") or 0)) for m in team))
    budget = p.get("budget_hours")
    hours = _hours(v, p.id)
    lines.append("- **%s:** %g%s" % (L["hours"], hours, (" " + L["of"] % budget) if budget else ""))
    tk = p.get("ticketing") or {}
    if tk.get("project_key") or tk.get("board"):
        lines.append("- **%s:** %s %s" % (L["tk"], tk.get("project_key", ""), tk.get("board", "")))
    if p.get("repos"):
        lines.append("- **%s:** " % L["repos"] + ", ".join(str(r) for r in p.get("repos")))
    return "\n".join(lines)


def open_decisions(p):
    d = os.path.join(os.path.dirname(p.path), "decisions")
    out = []
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".md"):
                n = read_note(os.path.join(d, f))
                if str(n.get("status", "")) in ("proposed", "draft", ""):
                    out.append("- [[%s]] %s (%s)" % (f[:-3], n.get("title", ""), n.get("status") or "?"))
    return "\n".join(out) or "- —"


def handover(v, code, to, date=None, by=None):
    p = v.project(code)
    if not p:
        raise BrainError("project %s not found" % code)
    to = slugify(to)
    newp = v.person(to)
    if not newp:
        raise BrainError("%s has no card in people/" % to)
    date = date or today()
    old = str(p.get("pm") or "")
    if old.lower() == to:
        raise BrainError("%s is already PM of %s" % (to, p.id))
    hist = [dict(h) for h in (p.get("pm_history") or []) if isinstance(h, dict)]
    day_before = (parse_date(date) - datetime.timedelta(days=1)).isoformat()
    for h in hist:
        if str(h.get("person", "")).lower() == old.lower() and not h.get("to"):
            h["to"] = max(day_before, str(h.get("from") or day_before))
    if old and old != "TBD" and not any(str(h.get("person", "")).lower() == old.lower() for h in hist):
        hist.append({"person": old, "from": p.get("start") or "", "to": day_before})
    hist.append({"person": to, "from": date})
    warnings = []
    if not newp.get("can_pm"):
        warnings.append("%s has can_pm: false in their card" % to)
    update_frontmatter(p.path, {"pm": to, "pm_history": hist, "updated": today()})
    v.invalidate()
    p = v.project(code)
    recent = "\n".join(read_log(v, p.id, limit=15)) or "- none"
    vals = {"CODE": p.id, "NAME": p.get("name", p.id), "FROM": old or "TBD", "TO": to, "TODAY": date,
            "SNAPSHOT": snapshot(v, p), "DECISIONS": open_decisions(p), "RECENT_LOG": recent}
    path = os.path.join(os.path.dirname(p.path), "HANDOVER-%s.md" % date)
    n = 2
    while os.path.exists(path):
        path = os.path.join(os.path.dirname(p.path), "HANDOVER-%s-%d.md" % (date, n))
        n += 1
    write_text(path, render_note(v.template("handover.md"), vals))
    add_log(v, p.id, "PM handover: %s → %s (%s)" % (old or "TBD", to, os.path.basename(path)),
            person=by or load_user_config().get("person"), date=date)
    digest.run(v)
    return path, warnings
