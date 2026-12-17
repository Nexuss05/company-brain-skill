"""Generated digests: the whole company in a few hundred tokens.

projects/_portfolio.md, people/_roster.md, people/_skills-matrix.md, clients/_index.md,
the "Approved lessons" blocks of playbooks and company rules, and the project lists in people and client cards.
Files are rewritten only when their content changes (no Git noise).
"""
import os
import re

from . import staffing
from .labels import t
from .vault import ACTIVE_EXCLUDED, read_text, today, write_text


def _cell(s, n=80):
    s = " ".join(str(s if s is not None else "").split()).replace("|", "/")
    return s if len(s) <= n else s[: n - 1] + "…"


def _write_if_changed(path, text, changed, v):
    old = read_text(path) if os.path.exists(path) else None
    # ignore the date line when comparing, so an unchanged digest is not rewritten every day
    strip = lambda s: re.sub(r"(?m)^> .*brain\.py digest.*$", "", s or "")
    if old is None or strip(old) != strip(text):
        write_text(path, text)
        changed.append(v.rel(path))


def replace_block(text, name, content):
    start, end = "<!-- brain:%s:start -->" % name, "<!-- brain:%s:end -->" % name
    if start not in text or end not in text:
        return text
    pre, rest = text.split(start, 1)
    _, post = rest.split(end, 1)
    return pre + start + "\n" + content.rstrip("\n") + ("\n" if content.strip() else "") + end + post


def _next_milestone(p):
    ms = [m for m in (p.get("milestones") or []) if isinstance(m, dict) and str(m.get("status", "open")) != "done"]
    ms.sort(key=lambda m: str(m.get("due") or "9999"))
    if not ms:
        return ""
    m = ms[0]
    return "%s %s" % (m.get("name", ""), m.get("due") or "")


def portfolio(v, changed):
    lang = v.language
    phases = v.all_phases()
    labels = v.phase_labels()
    rows_active, rows_closed = [], []
    for p in sorted(v.projects(), key=lambda p: (phases.index(p.get("phase")) if p.get("phase") in phases else 99, p.id)):
        team = ", ".join("%s %g%%" % (m.get("person"), float(m.get("pct") or 0)) for m in (p.get("team") or [])
                         if isinstance(m, dict) and m.get("person") and staffing._active_on(m, today()))
        row = "| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            p.id, _cell(p.get("name"), 40), p.get("client", ""), p.get("type", ""),
            labels.get(p.get("phase"), p.get("phase", "")), p.get("health", ""), p.get("pm", ""),
            _cell(team, 60), _cell(_next_milestone(p), 40), _cell(p.get("next_step"), 90), p.get("updated", ""))
        (rows_closed if str(p.get("phase")) in ACTIVE_EXCLUDED else rows_active).append(row)
    head = "| %s |" % " | ".join(t(lang, k) for k in ("code", "name", "client", "type", "phase", "health", "pm", "team",
                                                    "next_milestone", "next_step", "updated"))
    sep = "|" + "---|" * 11
    out = ["# %s — %s" % (t(lang, "portfolio"), v.company), "", "> " + t(lang, "generated", date=today()), "",
           "## %s (%d)" % (t(lang, "active_projects"), len(rows_active)), "", head, sep] + rows_active
    if rows_closed:
        out += ["", "## %s (%d)" % (t(lang, "closed_projects"), len(rows_closed)), "", head, sep] + rows_closed
    _write_if_changed(v.p("projects", "_portfolio.md"), "\n".join(out) + "\n", changed, v)


def roster(v, changed):
    lang = v.language
    rows = {r["person"]: r for r in staffing.load(v)}
    out = ["# %s — %s" % (t(lang, "roster"), v.company), "", "> " + t(lang, "generated", date=today()), "",
           "| id | %s |" % " | ".join(t(lang, k) for k in ("name", "role", "seniority", "areas", "top_skills", "load",
                                                          "free", "projects")),
           "|" + "---|" * 9]
    for p in sorted(v.people(active_only=True), key=lambda p: p.id):
        r = rows.get(p.id.lower(), {})
        skills = staffing.effective_skills(v, p)
        top = sorted(skills.items(), key=lambda kv: (-kv[1]["level"], kv[0]))[:6]
        top_s = ", ".join("%s %g%s" % (k, i["declared"] or round(i["level"], 1), "+" if i["evidence"] and i["declared"] else "")
                          for k, i in top)
        projs = ", ".join("%s %g%%" % (a["project"], a["pct"]) for a in r.get("projects", [])) or "—"
        loadtxt = "%g%%" % r.get("effective_pct", 0) + (" ⚠" if r.get("overloaded") else "")
        if r.get("unavailable"):
            loadtxt += " (%s)" % t(lang, "on_leave")
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            p.id, _cell(p.get("name"), 30), _cell(p.get("role"), 30), p.get("seniority", ""),
            ", ".join(p.get("areas") or []), _cell(top_s, 70), loadtxt, r.get("free_h_week", ""), _cell(projs, 60)))
    _write_if_changed(v.p("people", "_roster.md"), "\n".join(out) + "\n", changed, v)


def skills_matrix(v, changed):
    lang = v.language
    by_skill = {}
    for p in v.people(active_only=True):
        for s, info in staffing.effective_skills(v, p).items():
            by_skill.setdefault(s, []).append((info["level"], p.id, info))
    tax = v.skill_taxonomy()
    area_of = {}
    for area, skills in tax.items():
        for s in skills or []:
            area_of.setdefault(str(s), area)
    out = ["# %s — %s" % (t(lang, "skills_matrix"), v.company), "", "> " + t(lang, "generated", date=today()), "",
           "| %s | %s | %s |" % (t(lang, "skill"), t(lang, "areas"), t(lang, "people")), "|---|---|---|"]
    for s in sorted(by_skill, key=lambda s: (area_of.get(s, "zz"), s)):
        people = sorted(by_skill[s], key=lambda x: (-x[0], x[1]))
        cells = ", ".join("%s %g%s" % (pid, info["declared"] or round(lvl, 1),
                                       "+" if info["evidence"] and info["declared"] else "")
                          for lvl, pid, info in people)
        out.append("| %s | %s | %s |" % (s, area_of.get(s, ""), cells))
    _write_if_changed(v.p("people", "_skills-matrix.md"), "\n".join(out) + "\n", changed, v)


def clients_index(v, changed):
    lang = v.language
    out = ["# %s — %s" % (t(lang, "clients"), v.company), "", "> " + t(lang, "generated", date=today()), "",
           "| id | %s | %s | %s |" % (t(lang, "name"), t(lang, "status"), t(lang, "projects")), "|---|---|---|---|"]
    for c in sorted(v.clients(), key=lambda c: c.id):
        projs = [p for p in v.projects() if str(p.get("client", "")).lower() == c.id.lower()]
        out.append("| %s | %s | %s | %s |" % (c.id, _cell(c.get("name"), 40), c.get("status", ""),
                                             ", ".join("%s (%s)" % (p.id, p.get("phase")) for p in projs) or "—"))
    _write_if_changed(v.p("clients", "_index.md"), "\n".join(out) + "\n", changed, v)


def _lesson_line(v, l):
    from .lessons import summary
    base = os.path.splitext(os.path.basename(l.path))[0]
    do = summary(l)
    who = v.person_name(l.get("author"))
    src = (" · " + str(l.get("project"))) if l.get("project") else ""
    return "- **%s**%s ([[%s|%s]] · %s%s)" % (l.get("title", l.id), (" — " + do) if do else "", base, l.id, who, src)


def lesson_blocks(v, changed=None):
    changed = [] if changed is None else changed
    lang = v.language
    lessons = v.lessons()
    pb_dir = v.p("playbooks")
    if os.path.isdir(pb_dir):
        for f in sorted(os.listdir(pb_dir)):
            if not f.endswith(".md") or f.startswith("_"):
                continue
            ptype = f[:-3]
            items = [l for l in lessons if str(l.get("scope")) == "playbook" and l.get("type") == ptype]
            content = "\n".join(_lesson_line(v, l) for l in items) or "_%s_" % t(lang, "lessons_none")
            path = os.path.join(pb_dir, f)
            text = read_text(path)
            new = replace_block(text, "lessons", content)
            if new != text:
                write_text(path, new)
                changed.append(v.rel(path))
    rules = v.p("company", "rules.md")
    if os.path.exists(rules):
        items = [l for l in lessons if str(l.get("scope")) == "company"]
        content = "\n".join(_lesson_line(v, l) for l in items) or "_%s_" % t(lang, "lessons_none")
        text = read_text(rules)
        new = replace_block(text, "lessons", content)
        if new != text:
            write_text(rules, new)
            changed.append(v.rel(rules))
    return changed


def note_project_blocks(v, changed):
    """The 'Projects' list at the bottom of people and client cards."""
    lang = v.language
    labels = v.phase_labels()
    for person in v.people():
        pid = person.id.lower()
        lines = []
        for p, roles in staffing._person_history(v, pid):
            lines.append("- [[%s/STATUS|%s]] — %s · %s" % (p.id, p.id, ", ".join(sorted(set(str(r) for r in roles))),
                                                          labels.get(p.get("phase"), p.get("phase", ""))))
        text = read_text(person.path)
        new = replace_block(text, "projects", "\n".join(lines))
        if new != text:
            write_text(person.path, new)
            changed.append(v.rel(person.path))
    for c in v.clients():
        lines = ["- [[%s/STATUS|%s]] — %s · %s" % (p.id, p.id, p.get("name", ""), labels.get(p.get("phase"), p.get("phase", "")))
                 for p in v.projects() if str(p.get("client", "")).lower() == c.id.lower()]
        text = read_text(c.path)
        new = replace_block(text, "projects", "\n".join(lines))
        if new != text:
            write_text(c.path, new)
            changed.append(v.rel(c.path))


def run(v):
    v.invalidate()
    changed = []
    portfolio(v, changed)
    roster(v, changed)
    skills_matrix(v, changed)
    clients_index(v, changed)
    lesson_blocks(v, changed)
    note_project_blocks(v, changed)
    v.invalidate()
    return changed
