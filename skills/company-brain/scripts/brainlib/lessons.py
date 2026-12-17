"""Lessons: from one person's discovery to a practice for everyone."""
import os
import re

from .ops import BrainError, flow_items, next_id, render_note
from .vault import load_user_config, read_text, slugify, today, update_frontmatter, write_text

SCOPES = ["candidate", "project", "playbook", "company", "archived"]
APPROVED = ("project", "playbook", "company")
_DO = re.compile(r"^\*\*(?:Do|Cosa fare|Practice|Pratica)\s*:\*\*\s*(.+)$", re.M | re.I)


def add(v, title, author=None, project=None, ptype=None, tags=None, skills=None, evidence=None, do=None, when=None,
        why=None):
    author = slugify(author or load_user_config().get("person") or "")
    if not author:
        raise BrainError("who is the author? pass --author or run `brain.py setup --person <id>`")
    p = v.project(project) if project else None
    if project and not p:
        raise BrainError("project %s not found" % project)
    ptype = ptype or (p.get("type") if p else "") or ""
    folder = v.p("lessons")
    lid = next_id(folder, "L")
    path = os.path.join(folder, "%s-%s.md" % (lid, slugify(title)[:50]))
    vals = {"ID": lid, "TITLE": title, "AUTHOR": author, "PROJECT": p.id if p else "", "TYPE": ptype,
            "TAGS": flow_items([slugify(t) for t in (tags or [])]),
            "SKILLS": flow_items([slugify(s) for s in (skills or [])]),
            "EVIDENCE": flow_items(evidence or []), "TODAY": today()}
    text = render_note(v.template("lesson.md"), vals)
    for label, value in (("When|Quando", when), ("Do|Cosa fare", do), ("Why|Perché", why)):
        if value:
            text = re.sub(r"(?m)^(\*\*(?:%s):\*\*)[ \t]*$" % label, lambda m: m.group(1) + " " + value, text, count=1)
    write_text(path, text)
    v.invalidate()
    return lid, path


def find(v, lid):
    lid = str(lid).upper()
    for l in v.lessons():
        if l.id.upper() == lid or os.path.basename(l.path).upper().startswith(lid + "-"):
            return l
    return None


def can_approve(v, person, scope, lesson):
    person = slugify(person or "")
    admins = v.admins()
    company = v.approvers("company")
    playbook = v.approvers("playbook")
    proj = v.project(lesson.get("project")) if lesson.get("project") else None
    pm = str(proj.get("pm", "")).lower() if proj else ""
    if scope == "company":
        allowed = set(company + admins)
    elif scope == "playbook":
        allowed = set(playbook + company + admins)
    elif scope == "project":
        allowed = set(playbook + company + admins + ([pm] if pm else []))
    else:  # archived, candidate
        allowed = set(playbook + company + admins + ([pm] if pm else []))
    if not (company or playbook or admins):
        return True, "no approvers configured in brain.yaml: allowed (set `admins` and `approvers` to restrict)"
    return person in allowed, None


def promote(v, lid, to, by=None):
    if to not in SCOPES:
        raise BrainError("scope must be one of %s" % ", ".join(SCOPES))
    l = find(v, lid)
    if not l:
        raise BrainError("lesson %s not found" % lid)
    by = slugify(by or load_user_config().get("person") or "")
    ok, note = can_approve(v, by, to, l)
    if not ok:
        raise BrainError("%s cannot approve scope '%s' (see approvers in brain.yaml); propose it to an approver" % (by or "unknown person", to))
    upd = {"scope": to}
    if to in APPROVED or to == "archived":
        upd["approved_by"] = by
        upd["approved"] = today()
    update_frontmatter(l.path, upd)
    v.invalidate()
    from . import digest
    digest.lesson_blocks(v)
    return l, note


def summary(lesson):
    m = _DO.search(lesson.body or "")
    if m and m.group(1).strip():
        return m.group(1).strip()
    return ""


def listing(v, scope=None, project=None, author=None):
    out = []
    for l in v.lessons():
        if scope and str(l.get("scope", "")) != scope:
            continue
        if project and str(l.get("project", "")).lower() != project.lower():
            continue
        if author and str(l.get("author", "")).lower() != author.lower():
            continue
        out.append(l)
    return out


def _playbook_bullets(v, ptype, limit):
    path = v.p("playbooks", "%s.md" % ptype)
    if not ptype or not os.path.exists(path):
        return []
    text = read_text(path)
    text = re.sub(r"<!-- brain:lessons:start -->.*?<!-- brain:lessons:end -->", "", text, flags=re.S)
    out = []
    for m in re.finditer(r"(?m)^- (.+)$", text):
        out.append(m.group(1).strip())
        if len(out) >= limit:
            break
    return out


def for_context(v, project=None, limit=5):
    """Most relevant practices for a project: its lessons, its type's playbook, company rules."""
    p = v.project(project) if project else None
    ptype = p.get("type") if p else None
    stack = set(slugify(s) for s in ((p.get("stack") or []) if p else []))
    ranked = []
    for l in v.lessons():
        sc = str(l.get("scope", ""))
        if sc not in APPROVED:
            continue
        if sc == "project" and (not p or str(l.get("project", "")).lower() != p.id.lower()):
            continue
        if sc == "playbook" and (not ptype or l.get("type") != ptype):
            continue
        weight = {"project": 3.0, "playbook": 2.0, "company": 1.5}[sc]
        overlap = len(stack & set(slugify(t) for t in (l.get("tags") or []) + (l.get("skills") or [])))
        recency = str(l.get("approved") or l.get("created") or "")
        ranked.append((weight + 0.5 * overlap, recency, l))
    ranked.sort(key=lambda x: (x[0], x[1]), reverse=True)
    out = []
    for _, _, l in ranked[:limit]:
        out.append({"id": l.id, "title": l.get("title", l.id), "author": l.get("author", ""),
                    "scope": l.get("scope"), "project": l.get("project", ""), "do": summary(l)})
    if len(out) < limit and ptype:
        for b in _playbook_bullets(v, ptype, limit - len(out)):
            out.append({"id": "", "title": b, "author": "", "scope": "playbook-starter", "project": "", "do": ""})
    return out
