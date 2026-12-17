"""Creating and updating the vault and its notes: init, update, setup, new-*, log, import."""
import csv
import io
import os
import re
import shutil
import subprocess

from . import yamlish
from .vault import (LANGUAGES, SKILL_ROOT, TEMPLATES, VERSION, Vault, load_user_config, read_note, read_text,
                    render, save_user_config, slugify, split_frontmatter, today, update_frontmatter, write_text)

PROVIDERS = ["jira", "linear", "github", "gitlab", "azure-devops", "youtrack", "custom", "none"]
DEFAULT_ACCESS = {"jira": "mcp", "linear": "mcp", "github": "mcp", "gitlab": "rest", "azure-devops": "mcp",
                  "youtrack": "rest", "custom": "mcp", "none": "none"}
DEFAULT_KEYS = {"github": r"#\d+", "gitlab": r"#\d+", "azure-devops": r"#\d+"}
DEFAULT_KEY = r"[A-Z][A-Z0-9]+-\d+"
HOSTINGS = ["git", "nas", "gcp-mcp"]
DATA_DIRS = ["people", "clients", "projects", "lessons", "worklog"]


class BrainError(Exception):
    pass


# ------------------------------------------------------------------ rendering

def _yaml_escape(v):
    return str(v).replace("\\", "\\\\").replace('"', '\\"')


def flow_items(items):
    """['a', 'PR #8'] -> 'a, "PR #8"' for use inside [..] in a template."""
    return ", ".join(yamlish.dump_value(str(x), flow=True) for x in items if str(x).strip())


def render_note(template, values):
    """Render a note template: YAML-escaped values in the front matter, raw values in the body."""
    text = template.replace("\r\n", "\n")
    m = re.match(r"\A(---\n.*?\n---\n)(.*)\Z", text, re.S)
    if not m:
        return render(text, values)
    fm_vals = {}
    for k, v in values.items():
        fm_vals[k] = v if k.endswith("_FLOW") or k in ("AREAS", "TAGS", "SKILLS", "EVIDENCE") else (
            _yaml_escape(v) if v is not None else "")
    return render(m.group(1), fm_vals) + render(m.group(2), values)


TOKEN_ENVS = {"github": "GITHUB_TOKEN", "gitlab": "GITLAB_TOKEN", "youtrack": "YOUTRACK_TOKEN"}


def _base_values(company, language, ticketing, hosting, auto_push, access, site, key_pattern):
    return {
        "COMPANY": company, "LANGUAGE": language, "LANGUAGE_NAME": LANGUAGES.get(language, "English"),
        "TODAY": today(), "VERSION": VERSION, "HOSTING": hosting,
        "AUTO_PUSH": "true" if auto_push else "false", "TICKETING": ticketing,
        "TICKETING_ACCESS": access, "TICKETING_SITE": site or "", "KEY_PATTERN": key_pattern,
        "TOKEN_ENV": TOKEN_ENVS.get(ticketing, "TICKETING_TOKEN"),
    }


def _values_from_vault(v):
    t = v.ticketing()
    sync = v.cfg.get("sync") or {}
    return _base_values(v.company, v.language, t.get("provider", "none"), v.cfg.get("hosting", "git"),
                        sync.get("auto_push", False), t.get("access", "none"), t.get("site", ""),
                        t.get("key_pattern", DEFAULT_KEY))


DOTFILES = {"gitignore.txt": ".gitignore", "gitattributes.txt": ".gitattributes"}


def _walk(src):
    for base, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith((".pyc",)) or f == ".DS_Store":
                continue
            full = os.path.join(base, f)
            yield full, os.path.relpath(full, src)


def _copy_tree(src, dst, values, render_md=True, overwrite=True, changed=None, skip_render_under=None,
               yaml_values=None):
    if not os.path.isdir(src):
        return
    for full, rel in _walk(src):
        target = os.path.join(dst, rel)
        if rel in DOTFILES:
            target = os.path.join(dst, DOTFILES[rel])
        if not overwrite and os.path.exists(target):
            continue
        text = read_text(full)
        no_render = skip_render_under and rel.replace(os.sep, "/").startswith(skip_render_under)
        if render_md and not no_render:
            vals = yaml_values if (yaml_values and rel.endswith((".yaml", ".yml"))) else values
            text = render(text, vals)
        old = read_text(target) if os.path.exists(target) else None
        if old != text:
            write_text(target, text)
            if changed is not None:
                changed.append(rel.replace(os.sep, "/"))


def _agents_from_claude(text):
    return text.replace("@INDEX.md", "Read `INDEX.md` now: it says which files to read for each task.")


def _install_system(root, values, language, changed):
    """Everything that `update` may overwrite: instructions, guides, templates, scripts."""
    if not os.path.isdir(os.path.join(TEMPLATES, "system")):
        raise BrainError("skill templates not found: run this command from the Company Brain skill, not from a vault copy")
    _copy_tree(os.path.join(TEMPLATES, "system"), root, values, changed=changed)
    _copy_tree(os.path.join(TEMPLATES, "i18n", language, "system"), root, values, changed=changed,
               skip_render_under="_system/templates/")
    claude = read_text(os.path.join(root, "CLAUDE.md"))
    agents = _agents_from_claude(claude)
    ap = os.path.join(root, "AGENTS.md")
    if not os.path.exists(ap) or read_text(ap) != agents:
        write_text(ap, agents)
        changed.append("AGENTS.md")
    refs = os.path.join(SKILL_ROOT, "references", "ticketing")
    if os.path.isdir(refs):
        for f in sorted(os.listdir(refs)):
            if f.endswith(".md"):
                text = read_text(os.path.join(refs, f))
                tp = os.path.join(root, "_system", "guides", "ticketing", f)
                if not os.path.exists(tp) or read_text(tp) != text:
                    write_text(tp, text)
                    changed.append("_system/guides/ticketing/" + f)
    scripts_src = os.path.join(SKILL_ROOT, "scripts")
    scripts_dst = os.path.join(root, "_system", "scripts")
    for full, rel in _walk(scripts_src):
        if not rel.endswith(".py"):
            continue
        target = os.path.join(scripts_dst, rel)
        text = read_text(full)
        if not os.path.exists(target) or read_text(target) != text:
            write_text(target, text)
            changed.append("_system/scripts/" + rel.replace(os.sep, "/"))
    vp = os.path.join(root, "_system", "VERSION")
    if not os.path.exists(vp) or read_text(vp).strip() != VERSION:
        write_text(vp, VERSION + "\n")
        changed.append("_system/VERSION")


# ------------------------------------------------------------------ init / update

def init_vault(target, company, language="en", ticketing="none", hosting="git", auto_push=True, access=None,
               site="", key_pattern=None, git_init=False):
    target = os.path.abspath(os.path.expanduser(target))
    if os.path.exists(os.path.join(target, "brain.yaml")):
        raise BrainError("a brain already exists in %s (use `update` to refresh its system files)" % target)
    if os.path.isdir(target) and [f for f in os.listdir(target) if not f.startswith(".")]:
        raise BrainError("%s is not empty: choose an empty or new folder" % target)
    language = language if language in LANGUAGES else "en"
    ticketing = ticketing if ticketing in PROVIDERS else "none"
    hosting = hosting if hosting in HOSTINGS else "git"
    access = access or DEFAULT_ACCESS[ticketing]
    key_pattern = key_pattern or DEFAULT_KEYS.get(ticketing, DEFAULT_KEY)
    values = _base_values(company, language, ticketing, hosting, auto_push, access, site, key_pattern)
    yvals = dict(values)
    yvals["COMPANY"] = _yaml_escape(company)
    yvals["TICKETING_SITE"] = _yaml_escape(site or "")
    yvals["KEY_PATTERN"] = key_pattern.replace("'", "''")
    if not os.path.isdir(target):
        os.makedirs(target)
    changed = []
    _install_system(target, values, language, changed)
    _copy_tree(os.path.join(TEMPLATES, "data"), target, values, overwrite=False, changed=changed, yaml_values=yvals)
    _copy_tree(os.path.join(TEMPLATES, "i18n", language, "data"), target, values, overwrite=False, changed=changed,
               yaml_values=yvals)
    for d in DATA_DIRS:
        p = os.path.join(target, d)
        if not os.path.isdir(p):
            os.makedirs(p)
        write_text(os.path.join(p, ".gitkeep"), "")
    if git_init and not os.path.isdir(os.path.join(target, ".git")):
        try:
            subprocess.run(["git", "init", "-q"], cwd=target, check=True, timeout=30)
            subprocess.run(["git", "symbolic-ref", "HEAD", "refs/heads/main"], cwd=target, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass
    from . import digest
    digest.run(Vault(target))
    return target, changed


def update_vault(v):
    """Refresh system files from the skill; company data are never touched. New data files are only added."""
    values = _values_from_vault(v)
    yvals = dict(values)
    yvals["COMPANY"] = _yaml_escape(values["COMPANY"])
    changed = []
    _install_system(v.root, values, v.language, changed)
    _copy_tree(os.path.join(TEMPLATES, "data"), v.root, values, overwrite=False, changed=changed, yaml_values=yvals)
    _copy_tree(os.path.join(TEMPLATES, "i18n", v.language, "data"), v.root, values, overwrite=False, changed=changed,
               yaml_values=yvals)
    bp = v.p("brain.yaml")
    txt = read_text(bp)
    new = re.sub(r"(?m)^brain_version:.*$", "brain_version: %s" % VERSION, txt)
    if new != txt:
        write_text(bp, new)
        changed.append("brain.yaml (brain_version)")
    return changed


# ------------------------------------------------------------------ machine setup

def setup_machine(vault_root, person=None, maps=None, worklog=None):
    cfg = load_user_config()
    if vault_root:
        cfg["vault"] = os.path.abspath(os.path.expanduser(vault_root))
    if person:
        cfg["person"] = person
    if maps:
        repos = cfg.get("repos") or {}
        for m in maps:
            if "=" not in m:
                raise BrainError("--map wants PATH=CODE, got %s" % m)
            path, code = m.rsplit("=", 1)
            repos[os.path.abspath(os.path.expanduser(path))] = code.strip().upper()
        cfg["repos"] = repos
    if worklog is not None:
        cfg.setdefault("worklog", {})["enabled"] = bool(worklog)
    save_user_config(cfg)
    return cfg


# ------------------------------------------------------------------ notes

def _unique(path_fn, base):
    cand, n = base, 2
    while os.path.exists(path_fn(cand)):
        cand = "%s-%d" % (base, n)
        n += 1
    return cand


LEGAL_SUFFIXES = {"srl", "srls", "spa", "s-p-a", "s-r-l", "sas", "snc", "sa", "inc", "corp", "corporation", "co", "ltd",
                  "limited", "llc", "llp", "plc", "gmbh", "ag", "bv", "nv", "oy", "ab", "as", "sl", "sarl", "kg", "pty"}


def core_name(name):
    """'Acme S.p.A.' -> 'acme': the name without legal-form suffixes, for ids and duplicate checks."""
    s = slugify(name)
    s = re.sub(r"(?:-(?:s-p-a|s-r-l|s-a-s|s-n-c))+$", "", s)
    parts = s.split("-")
    while len(parts) > 1 and parts[-1] in LEGAL_SUFFIXES:
        parts.pop()
    return "-".join(parts)


def new_client(v, name, cid=None, sector="", country="", status="active", force=False):
    cid = slugify(cid) if cid else core_name(name)
    if not cid:
        raise BrainError("client name is empty")
    if v.client(cid):
        raise BrainError("client %s already exists" % cid)
    mine = core_name(name)
    for c in ([] if force else v.clients()):
        other = core_name(c.get("name", "")) or c.id
        if other == mine or other.startswith(mine + "-") or mine.startswith(other + "-") or c.id == cid:
            raise BrainError("a similar client exists: %s (%s). Use --force if it is really a different client" % (c.get("name"), c.id))
    path = v.p("clients", cid + ".md")
    text = render_note(v.template("client.md"), {"ID": cid, "NAME": name, "TODAY": today()})
    write_text(path, text)
    upd = {}
    if sector:
        upd["sector"] = sector
    if country:
        upd["country"] = country
    if status != "active":
        upd["status"] = status
    if upd:
        update_frontmatter(path, upd)
    v.invalidate()
    return path


def project_code(v, name, client):
    c = v.client(client) if client and client != "internal" else None
    cname = slugify(c.id if c else "", upper=True)
    pname = slugify(name, upper=True)
    code = pname if not cname or pname.startswith(cname) else "%s-%s" % (cname, pname)
    code = code[:32].rstrip("-")
    return _unique(lambda x: v.p("projects", x), code)


def new_project(v, name, client="internal", ptype="", pm="", code=None, phase=None, person=None, team=None,
                repos=None, project_key=""):
    client = slugify(client) if client and client != "internal" else "internal"
    if client != "internal" and not v.client(client):
        raise BrainError("client %s not found: create it first with `brain.py new-client`" % client)
    for p in v.projects():
        if slugify(p.get("name", "")) == slugify(name) and str(p.get("client")) == client:
            raise BrainError("project %s already exists (%s)" % (name, p.id))
    code = slugify(code, upper=True) if code else project_code(v, name, client)
    if os.path.exists(v.p("projects", code)):
        raise BrainError("project %s already exists" % code)
    phase = phase or v.phases()[0]
    if phase not in v.all_phases():
        raise BrainError("unknown phase %s (phases: %s)" % (phase, ", ".join(v.all_phases())))
    warnings = []
    if ptype and v.project_types() and ptype not in v.project_types():
        warnings.append("type %s is not in project_types of brain.yaml" % ptype)
    if pm and not v.person(pm):
        warnings.append("PM %s has no card in people/" % pm)
    vals = {"CODE": code, "NAME": name, "CLIENT": client, "TYPE": ptype or "TBD", "PHASE": phase,
            "PM": slugify(pm) if pm else "TBD", "TODAY": today(), "PERSON": person or slugify(pm) or "TBD"}
    d = v.p("projects", code)
    write_text(os.path.join(d, "STATUS.md"), render_note(v.template("project-status.md"), vals))
    write_text(os.path.join(d, "LOG.md"), render_note(v.template("project-log.md"), vals))
    for sub in ("decisions", "docs"):
        write_text(os.path.join(d, sub, ".gitkeep"), "")
    upd = {}
    if team:
        upd["team"] = team
    if repos:
        upd["repos"] = repos
    if project_key:
        upd["ticketing"] = {"project_key": project_key, "board": "", "default_issue": ""}
    if not pm:
        upd["pm_history"] = []
    if upd:
        update_frontmatter(os.path.join(d, "STATUS.md"), upd)
    v.invalidate()
    return os.path.join(d, "STATUS.md"), warnings


def parse_skills(text):
    """'python:4, react:3;k8s' -> {'python': 4, 'react': 3, 'k8s': 3}"""
    out = {}
    for part in re.split(r"[;,]", text or ""):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            k, lv = part.rsplit(":", 1)
            try:
                lvl = max(1, min(5, int(float(lv))))
            except ValueError:
                lvl = 3
        else:
            k, lvl = part, 3
        out[slugify(k)] = lvl
    return out


def new_person(v, name, role="", areas=None, seniority="mid", pid=None, skills=None, capacity=None, can_pm=None,
               ticketing_user="", git_user=""):
    pid = slugify(pid or name)
    if not pid:
        raise BrainError("name is empty")
    if v.person(pid):
        raise BrainError("person %s already exists" % pid)
    path = v.p("people", pid + ".md")
    areas = [slugify(a) for a in (areas or []) if a.strip()]
    vals = {"ID": pid, "NAME": name, "ROLE": role or "TBD", "SENIORITY": seniority or "mid",
            "AREAS": flow_items(areas), "TODAY": today()}
    write_text(path, render_note(v.template("person.md"), vals))
    upd = {}
    if skills:
        upd["skills"] = skills
    if capacity:
        upd["capacity_h_week"] = capacity
    if can_pm is not None:
        upd["can_pm"] = bool(can_pm)
    if ticketing_user:
        upd["ticketing_user"] = ticketing_user
    if git_user:
        upd["git_user"] = git_user
    if upd:
        update_frontmatter(path, upd)
    v.invalidate()
    return path


def next_id(folder, prefix, width=4):
    n = 0
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            m = re.match(r"^%s-(\d+)" % re.escape(prefix), f)
            if m:
                n = max(n, int(m.group(1)))
    return "%s-%0*d" % (prefix, width, n + 1)


def new_decision(v, code, title, person=None):
    p = v.project(code)
    if not p:
        raise BrainError("project %s not found" % code)
    d = os.path.join(os.path.dirname(p.path), "decisions")
    did = next_id(d, "ADR")
    path = os.path.join(d, "%s-%s.md" % (did, slugify(title)[:50]))
    write_text(path, render_note(v.template("decision.md"),
                                 {"ID": did, "TITLE": title, "CODE": p.id, "TODAY": today(), "PERSON": person or "TBD"}))
    return path


# ------------------------------------------------------------------ log

LOG_MARKER = "<!-- brain:log -->"


def log_line(date, person, ticket, text):
    text = " ".join(str(text).split())
    return "- %s · %s · %s · %s" % (date, person or "TBD", ticket or "—", text)


def add_log(v, code, text, ticket=None, person=None, date=None):
    p = v.project(code)
    if not p:
        raise BrainError("project %s not found" % code)
    path = os.path.join(os.path.dirname(p.path), "LOG.md")
    person = person or load_user_config().get("person") or "TBD"
    line = log_line(date or today(), person, ticket, text)
    content = read_text(path) if os.path.exists(path) else "# Log — %s\n\n%s\n" % (p.get("name", p.id), LOG_MARKER)
    if LOG_MARKER in content:
        content = content.replace(LOG_MARKER, LOG_MARKER + "\n" + line, 1)
    else:
        lines = content.split("\n")
        idx = next((i for i, l in enumerate(lines) if l.startswith("- ")), len(lines))
        lines.insert(idx, line)
        content = "\n".join(lines)
    write_text(path, content)
    return line


def read_log(v, code, limit=15, since=None):
    p = v.project(code)
    if not p:
        return []
    path = os.path.join(os.path.dirname(p.path), "LOG.md")
    if not os.path.exists(path):
        return []
    out = []
    for l in read_text(path).splitlines():
        if re.match(r"^- \d{4}-\d{2}-\d{2} · ", l):
            if since and l[2:12] < since:
                continue
            out.append(l)
            if limit and len(out) >= limit:
                break
    return out


# ------------------------------------------------------------------ import

def _split_list(s):
    return [x.strip() for x in re.split(r"[;|]", s or "") if x.strip()]


def import_csv(v, kind, path):
    created, skipped = [], []
    with io.open(path, "r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.DictReader(f, dialect=dialect))
    for r in rows:
        r = {(k or "").strip().lower(): (val or "").strip() for k, val in r.items()}
        name = r.get("name")
        if not name:
            continue
        try:
            if kind == "people":
                cap = r.get("capacity_h_week") or r.get("capacity")
                created.append(new_person(
                    v, name, role=r.get("role", ""), areas=_split_list(r.get("areas", "")),
                    seniority=r.get("seniority") or "mid", pid=r.get("id") or None,
                    skills=parse_skills(r.get("skills", "")), capacity=int(float(cap)) if cap else None,
                    can_pm=(r.get("can_pm", "").lower() in ("1", "true", "yes", "si", "sì")) if r.get("can_pm") else None,
                    ticketing_user=r.get("ticketing_user", ""), git_user=r.get("git_user", "")))
            elif kind == "clients":
                created.append(new_client(v, name, cid=r.get("id") or None, sector=r.get("sector", ""),
                                          country=r.get("country", ""), status=r.get("status") or "active"))
            elif kind == "projects":
                path_, _ = new_project(v, name, client=r.get("client") or "internal", ptype=r.get("type", ""),
                                       pm=r.get("pm", ""), code=r.get("code") or None, phase=r.get("phase") or None,
                                       repos=_split_list(r.get("repos", "")), project_key=r.get("project_key", ""))
                upd = {k: r[k] for k in ("start", "target_date") if r.get(k)}
                if upd:
                    update_frontmatter(path_, upd)
                created.append(path_)
            else:
                raise BrainError("unknown kind %s (people, clients, projects)" % kind)
        except BrainError as e:
            skipped.append("%s: %s" % (name, e))
    v.invalidate()
    return created, skipped
