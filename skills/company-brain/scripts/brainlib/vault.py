"""The vault: where it is, how its notes are read and written, and the per-machine config.

Standard library only. Every other module goes through here.
"""
import datetime
import io
import json
import os
import re
import unicodedata

from . import yamlish

VERSION = "1.0.0"

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEMPLATES = os.path.join(SKILL_ROOT, "templates")

LANGUAGES = {"en": "English", "it": "Italian"}

DEFAULT_PHASES = ["discovery", "analysis", "design", "development", "qa", "uat", "release", "maintenance", "closed"]
SPECIAL_PHASES = ["on-hold"]
ACTIVE_EXCLUDED = ("closed", "on-hold")

# files and folders the scripts never read as notes
SKIP_DIRS = {".git", ".brain", ".obsidian", "_dashboard", "node_modules", "#recycle", ".trash"}


# ------------------------------------------------------------------ small helpers

def today():
    """Today's date as YYYY-MM-DD (COMPANY_BRAIN_TODAY overrides it, for tests)."""
    return os.environ.get("COMPANY_BRAIN_TODAY") or datetime.date.today().isoformat()


def now_iso():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def parse_date(s):
    if not s:
        return None
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def days_between(a, b):
    da, db = parse_date(a), parse_date(b)
    if not da or not db:
        return None
    return (db - da).days


def slugify(text, upper=False):
    """ASCII file-safe id: 'Ångström Systems AB' -> 'angstrom-systems-ab'."""
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii")
    t = re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-")
    t = re.sub(r"-{2,}", "-", t)
    return t.upper() if upper else t.lower()


def read_text(path):
    """UTF-8 text with Unix newlines, whatever the platform or editor wrote (CRLF, BOM)."""
    with io.open(path, "r", encoding="utf-8-sig") as f:
        text = f.read()
    return text.replace("\r\n", "\n").replace("\r", "\n") if "\r" in text else text


def py_cmd():
    """How a person runs Python 3 on this machine, for the commands we print."""
    if os.name == "nt":
        import shutil
        return "py" if shutil.which("py") else "python"
    return "python3"


def shell_quote(path):
    """Quote a path for the command lines we print (spaces are common on Windows and macOS)."""
    path = str(path)
    return '"%s"' % path if (" " in path or "'" in path) else path


def norm_path(path):
    """Absolute, normalised, case-folded on case-insensitive systems (Windows): for comparisons only."""
    return os.path.normcase(os.path.normpath(os.path.abspath(os.path.expanduser(str(path)))))


def is_under(path, root):
    """True if path is root or inside it (Windows: case-insensitive, any separator)."""
    p, r = norm_path(path), norm_path(root)
    return p == r or p.startswith(r.rstrip(os.sep) + os.sep)


def safe_relpath(path, start):
    """os.path.relpath that does not fail across Windows drives."""
    try:
        return os.path.relpath(path, start)
    except ValueError:
        return os.path.basename(path)


def write_text(path, text):
    """Write a whole file at once (safe on network shares that dislike in-place edits)."""
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    tmp = path + ".tmp-brain"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def render(text, values):
    """Replace {{KEY}} placeholders."""
    def rep(m):
        k = m.group(1)
        return str(values[k]) if k in values and values[k] is not None else m.group(0)
    return re.sub(r"\{\{([A-Z0-9_]+)\}\}", rep, text)


# ------------------------------------------------------------------ front matter

_FM = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)


def split_frontmatter(text):
    m = _FM.match(text.replace("\r\n", "\n"))
    if not m:
        return {}, text
    try:
        fm = yamlish.loads(m.group(1)) or {}
    except yamlish.YamlError:
        fm = {"_yaml_error": True}
    if not isinstance(fm, dict):
        fm = {}
    return fm, text.replace("\r\n", "\n")[m.end():]


def join_frontmatter(fm, body):
    return "---\n" + yamlish.dumps(fm) + "---\n" + (body if body.startswith("\n") else "\n" + body if body else "\n")


class Note(object):
    def __init__(self, path, fm, body):
        self.path = path
        self.fm = fm
        self.body = body

    @property
    def id(self):
        return str(self.fm.get("id") or self.fm.get("code") or os.path.splitext(os.path.basename(self.path))[0])

    def get(self, key, default=None):
        v = self.fm.get(key, default)
        return default if v is None else v

    def __repr__(self):
        return "<Note %s>" % self.path


def read_note(path):
    fm, body = split_frontmatter(read_text(path))
    return Note(path, fm, body)


def write_note(path, fm, body):
    write_text(path, join_frontmatter(fm, body))


def update_frontmatter(path, updates):
    """Change some front matter keys, keeping every other line (and its comments) as it is."""
    text = read_text(path).replace("\r\n", "\n")
    m = _FM.match(text)
    if not m:
        fm = dict(updates)
        write_text(path, join_frontmatter(fm, text))
        return
    lines = m.group(1).split("\n")
    for key, value in updates.items():
        block = yamlish.dumps({key: value}).rstrip("\n").split("\n")
        start = None
        for i, ln in enumerate(lines):
            if re.match(r"^%s\s*:" % re.escape(key), ln) or re.match(r"^[\"']%s[\"']\s*:" % re.escape(key), ln):
                start = i
                break
        if start is None:
            lines.extend(block)
            continue
        end = start + 1
        while end < len(lines) and (lines[end].startswith(" ") or lines[end].startswith("- ") or lines[end] == "-"):
            end += 1
        lines[start:end] = block
    write_text(path, "---\n" + "\n".join(lines) + "\n---\n" + text[m.end():])


# ------------------------------------------------------------------ per-machine config

def state_dir():
    """Local, never shared: ~/.company-brain (COMPANY_BRAIN_HOME overrides)."""
    d = os.environ.get("COMPANY_BRAIN_HOME") or os.path.join(os.path.expanduser("~"), ".company-brain")
    return d


def config_path():
    return os.environ.get("COMPANY_BRAIN_CONFIG") or os.path.join(state_dir(), "config.json")


def load_user_config():
    p = config_path()
    try:
        with io.open(p, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        return {}


def save_user_config(cfg):
    p = config_path()
    d = os.path.dirname(p)
    if not os.path.isdir(d):
        os.makedirs(d)
    with io.open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(p + ".tmp", p)


def find_vault(explicit=None, start=None):
    """Explicit path → $COMPANY_BRAIN_VAULT → a brain.yaml above the cwd → the machine config."""
    for cand in (explicit, os.environ.get("COMPANY_BRAIN_VAULT")):
        if cand:
            cand = os.path.abspath(os.path.expanduser(cand))
            if os.path.isfile(os.path.join(cand, "brain.yaml")):
                return cand
    d = os.path.abspath(start or os.getcwd())
    while True:
        if os.path.isfile(os.path.join(d, "brain.yaml")) and os.path.isdir(os.path.join(d, "projects")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    v = load_user_config().get("vault")
    if v:
        v = os.path.abspath(os.path.expanduser(v))
        if os.path.isfile(os.path.join(v, "brain.yaml")):
            return v
    return None


# ------------------------------------------------------------------ git helpers (no subprocess)

def git_dir_for(path):
    """The .git directory of the repository containing path (handles worktrees), or None."""
    d = os.path.abspath(path)
    if os.path.isfile(d):
        d = os.path.dirname(d)
    while True:
        g = os.path.join(d, ".git")
        if os.path.isdir(g):
            return g
        if os.path.isfile(g):
            try:
                txt = read_text(g).strip()
                if txt.startswith("gitdir:"):
                    gd = txt.split(":", 1)[1].strip()
                    gd = gd if os.path.isabs(gd) else os.path.normpath(os.path.join(d, gd))
                    return gd
            except OSError:
                return None
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def git_branch(path):
    g = git_dir_for(path)
    if not g:
        return None
    try:
        head = read_text(os.path.join(g, "HEAD")).strip()
    except OSError:
        return None
    if head.startswith("ref:"):
        ref = head.split(":", 1)[1].strip()
        return ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ref
    return None


def git_remotes(path):
    g = git_dir_for(path)
    if not g:
        return []
    cfg = os.path.join(g, "config")
    if not os.path.isfile(cfg):
        common = os.path.join(g, "commondir")
        if os.path.isfile(common):
            cd = read_text(common).strip()
            cfg = os.path.join(os.path.normpath(os.path.join(g, cd)), "config")
    try:
        txt = read_text(cfg)
    except OSError:
        return []
    return re.findall(r"^\s*url\s*=\s*(\S+)", txt, re.M)


def git_toplevel(path):
    g = git_dir_for(path)
    if not g:
        return None
    if os.path.basename(g) == ".git":
        return os.path.dirname(g)
    return None


def normalize_repo(url):
    """git@host:org/repo.git, https://user@host/org/repo → host/org/repo (lowercase)."""
    u = str(url).strip().lower()
    u = re.sub(r"^[a-z+]+://", "", u)
    u = re.sub(r"^[^@/]+@", "", u)
    u = re.sub(r"^([^/:]+):\d+/", r"\1/", u)
    u = u.replace(":", "/", 1) if re.match(r"^[^/]+:[^/]", u) else u
    u = re.sub(r"\.git$", "", u).rstrip("/")
    return u


# ------------------------------------------------------------------ the vault

class Vault(object):
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self._cache = {}

    # paths
    def p(self, *parts):
        return os.path.join(self.root, *parts)

    def rel(self, path):
        return os.path.relpath(path, self.root).replace(os.sep, "/")

    # config files
    def _yaml(self, *parts):
        key = "yaml:" + "/".join(parts)
        if key not in self._cache:
            path = self.p(*parts)
            try:
                self._cache[key] = yamlish.loads(read_text(path)) or {}
            except (OSError, yamlish.YamlError):
                self._cache[key] = {}
        return self._cache[key]

    @property
    def cfg(self):
        return self._yaml("brain.yaml")

    @property
    def company(self):
        return self.cfg.get("company") or os.path.basename(self.root)

    @property
    def language(self):
        lang = str(self.cfg.get("language") or "en").lower()
        return lang if lang in LANGUAGES else "en"

    def ticketing(self):
        return self._yaml("integrations", "ticketing.yaml")

    def phases(self):
        data = self._yaml("company", "phases.yaml")
        items = data.get("phases") or []
        ids = [str(x.get("id")) if isinstance(x, dict) else str(x) for x in items]
        return ids or list(DEFAULT_PHASES)

    def phase_labels(self):
        data = self._yaml("company", "phases.yaml")
        out = {}
        for x in (data.get("phases") or []) + (data.get("special") or []):
            if isinstance(x, dict) and x.get("id"):
                out[str(x["id"])] = str(x.get("label") or x["id"])
            elif x:
                out[str(x)] = str(x)
        return out

    def all_phases(self):
        data = self._yaml("company", "phases.yaml")
        special = [str(x.get("id")) if isinstance(x, dict) else str(x) for x in (data.get("special") or [])]
        return self.phases() + (special or list(SPECIAL_PHASES))

    def project_types(self):
        t = self.cfg.get("project_types")
        if t:
            return [str(x) for x in t]
        return sorted(os.path.splitext(f)[0] for f in os.listdir(self.p("playbooks"))
                      if f.endswith(".md") and not f.startswith("_")) if os.path.isdir(self.p("playbooks")) else []

    def skill_taxonomy(self):
        data = self._yaml("company", "skills.yaml")
        return data.get("areas") or {}

    def approvers(self, scope):
        a = self.cfg.get("approvers") or {}
        return [str(x) for x in (a.get(scope) or [])]

    def admins(self):
        return [str(x) for x in (self.cfg.get("admins") or [])]

    def protected(self):
        return [str(x) for x in (self.cfg.get("protected") or
                                 ["CLAUDE.md", "AGENTS.md", "INDEX.md", "README.md", "brain.yaml", "_system/",
                                  "company/", "integrations/", "playbooks/"])]

    # notes
    def _notes(self, folder, pattern=None):
        d = self.p(folder)
        out = []
        if not os.path.isdir(d):
            return out
        for f in sorted(os.listdir(d)):
            if f.startswith(("_", ".")) or not f.endswith(".md"):
                continue
            if pattern and not re.match(pattern, f):
                continue
            try:
                out.append(read_note(os.path.join(d, f)))
            except (OSError, UnicodeDecodeError):
                continue
        return out

    def people(self, active_only=False):
        key = "people"
        if key not in self._cache:
            self._cache[key] = self._notes("people")
        ps = self._cache[key]
        return [p for p in ps if p.get("active", True) is not False] if active_only else ps

    def person(self, pid):
        pid = str(pid or "").strip().lower()
        for p in self.people():
            if p.id.lower() == pid or slugify(p.get("name", "")) == pid:
                return p
        return None

    def person_name(self, pid):
        p = self.person(pid)
        return p.get("name", pid) if p else (pid or "")

    def clients(self):
        if "clients" not in self._cache:
            self._cache["clients"] = self._notes("clients")
        return self._cache["clients"]

    def client(self, cid):
        cid = str(cid or "").strip().lower()
        for c in self.clients():
            if c.id.lower() == cid or slugify(c.get("name", "")) == cid:
                return c
        return None

    def projects(self, active_only=False):
        if "projects" not in self._cache:
            out = []
            d = self.p("projects")
            if os.path.isdir(d):
                for f in sorted(os.listdir(d)):
                    st = os.path.join(d, f, "STATUS.md")
                    if not f.startswith(("_", ".")) and os.path.isfile(st):
                        try:
                            n = read_note(st)
                        except (OSError, UnicodeDecodeError):
                            continue
                        if not n.fm.get("code"):
                            n.fm["code"] = f
                        out.append(n)
            self._cache["projects"] = out
        ps = self._cache["projects"]
        if active_only:
            return [p for p in ps if str(p.get("phase", "")) not in ACTIVE_EXCLUDED]
        return ps

    def project(self, code):
        code = str(code or "").strip().lower()
        for p in self.projects():
            if p.id.lower() == code or slugify(p.get("name", "")) == code:
                return p
        return None

    def project_dir(self, code):
        p = self.project(code)
        return os.path.dirname(p.path) if p else self.p("projects", code)

    def lessons(self):
        if "lessons" not in self._cache:
            self._cache["lessons"] = self._notes("lessons", r"^L-\d+")
        return self._cache["lessons"]

    def invalidate(self):
        self._cache = {}

    # templates: the vault's own copy first, then the skill's
    def template(self, name):
        for cand in (self.p("_system", "templates", name),
                     os.path.join(TEMPLATES, "i18n", self.language, "system", "_system", "templates", name),
                     os.path.join(TEMPLATES, "i18n", "en", "system", "_system", "templates", name)):
            if os.path.isfile(cand):
                return read_text(cand)
        raise IOError("template not found: %s" % name)

    # project lookup from a working directory
    def project_for_path(self, path, user_cfg=None):
        path = os.path.abspath(path)
        projects_dir = self.p("projects")
        if is_under(path, projects_dir) and norm_path(path) != norm_path(projects_dir):
            code = safe_relpath(path, projects_dir).split(os.sep)[0]
            if self.project(code):
                return self.project(code)
        cfg = user_cfg if user_cfg is not None else load_user_config()
        best = None
        for prefix, code in (cfg.get("repos") or {}).items():
            pre = os.path.abspath(os.path.expanduser(prefix))
            if is_under(path, pre) and (best is None or len(pre) > len(best[0])):
                best = (pre, code)
        if best and self.project(best[1]):
            return self.project(best[1])
        remotes = [normalize_repo(u) for u in git_remotes(path)]
        top = git_toplevel(path)
        base = os.path.basename(top).lower() if top else None
        if remotes or base:
            for p in self.projects():
                for r in (p.get("repos") or []):
                    nr = normalize_repo(r)
                    if nr in remotes:
                        return p
                    if "/" not in nr and (nr == base or any(x.endswith("/" + nr) for x in remotes)):
                        return p
        return None

    def ticket_pattern(self):
        pat = self.ticketing().get("key_pattern") or r"[A-Z][A-Z0-9]+-\d+"
        try:
            return re.compile(r"(?<![A-Za-z0-9])(%s)(?![0-9])" % pat)
        except re.error:
            return re.compile(r"(?<![A-Za-z0-9])([A-Z][A-Z0-9]+-\d+)(?![0-9])")

    NOT_KEYS = ("RELEASE", "HOTFIX", "FEATURE", "BUGFIX", "FIX", "CHORE", "DEPENDABOT", "RENOVATE", "V", "VERSION", "SPRINT")

    def ticket_from_branch(self, branch):
        """Ticket key in a branch name. Keys of known projects win; release/version-like names are ignored."""
        if not branch:
            return None
        text = branch.upper() if self.ticketing().get("uppercase_keys", True) else branch
        found = [m.group(1) for m in self.ticket_pattern().finditer(text)]
        if found:
            known = {str((p.get("ticketing") or {}).get("project_key") or "").upper() for p in self.projects()} - {""}
            for k in found:
                if k.split("-")[0].upper() in known:
                    return k
            for k in found:
                prefix = k.split("-")[0].upper()
                if prefix not in self.NOT_KEYS and not re.match(r"^V\d+$", prefix):
                    return k
        m = re.search(r"(?:^|[/_-])(\d+)(?:[/_-]|$)", branch)
        if m and str(self.ticketing().get("provider", "")).lower() in ("github", "gitlab", "azure-devops"):
            return "#" + m.group(1)
        return None

    # worklog (confirmed entries, shared)
    def worklog_entries(self, month=None, person=None, project=None):
        out = []
        d = self.p("worklog")
        if not os.path.isdir(d):
            return out
        months = [month] if month else sorted(os.listdir(d))
        for m in months:
            md = os.path.join(d, m)
            if not os.path.isdir(md):
                continue
            for f in sorted(os.listdir(md)):
                if not f.endswith(".jsonl"):
                    continue
                if person and os.path.splitext(f)[0] != person:
                    continue
                try:
                    for line in read_text(os.path.join(md, f)).splitlines():
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            e = json.loads(line)
                        except ValueError:
                            continue
                        if project and str(e.get("project", "")).lower() != str(project).lower():
                            continue
                        out.append(e)
                except OSError:
                    continue
        return out


def open_vault(explicit=None):
    root = find_vault(explicit)
    return Vault(root) if root else None
