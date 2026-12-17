"""Keeping the vault in sync with its Git remote. Never raises: problems go to ~/.company-brain/sync.log."""
import datetime
import io
import json
import os
import subprocess

from .vault import state_dir


def _log(msg):
    try:
        d = state_dir()
        if not os.path.isdir(d):
            os.makedirs(d)
        with io.open(os.path.join(d, "sync.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (datetime.datetime.now().replace(microsecond=0).isoformat(), msg))
    except OSError:
        pass


def _state(update=None):
    p = os.path.join(state_dir(), "state.json")
    try:
        with io.open(p, "r", encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {}
    if update is not None:
        st.update(update)
        try:
            with io.open(p + ".tmp", "w", encoding="utf-8") as f:
                json.dump(st, f, indent=1)
            os.replace(p + ".tmp", p)
        except OSError:
            pass
    return st


def _git(root, *args, **kw):
    timeout = kw.get("timeout", 30)
    try:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        extra = {"creationflags": 0x08000000} if os.name == "nt" else {}   # CREATE_NO_WINDOW: no console flash from hooks
        r = subprocess.run(["git", "-C", root] + list(args), capture_output=True, encoding="utf-8", errors="replace",
                           timeout=timeout, env=env, **extra)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)


def is_repo(root):
    return os.path.isdir(os.path.join(root, ".git"))


def has_remote(root):
    code, out = _git(root, "remote")
    return code == 0 and bool(out.strip())


def problem():
    return _state().get("sync_problem")


def pull(root, timeout=20):
    if not is_repo(root) or not has_remote(root):
        return True
    code, out = _git(root, "pull", "--rebase", "--autostash", "--quiet", timeout=timeout)
    if code != 0:
        if os.path.isdir(os.path.join(root, ".git", "rebase-merge")) or os.path.isdir(os.path.join(root, ".git", "rebase-apply")):
            _git(root, "rebase", "--abort")
        _log("pull failed: %s" % out.strip()[:500])
        _state({"sync_problem": "pull failed on %s: %s" % (datetime.date.today().isoformat(), out.strip()[:160])})
        return False
    if problem():
        _state({"sync_problem": None})
    return True


def commit(root, message):
    if not is_repo(root):
        return False
    _git(root, "add", "-A")
    code, _ = _git(root, "diff", "--cached", "--quiet")
    if code == 0:
        return False  # nothing to commit
    code, out = _git(root, "commit", "-q", "-m", message)
    if code != 0:
        _log("commit failed: %s" % out.strip()[:500])
        return False
    return True


def push(root, timeout=40):
    if not is_repo(root) or not has_remote(root):
        return True
    code, out = _git(root, "push", "-q", timeout=timeout)
    if code != 0 and ("rejected" in out or "fetch first" in out or "non-fast-forward" in out):
        if pull(root):
            code, out = _git(root, "push", "-q", timeout=timeout)
    if code != 0:
        _log("push failed: %s" % out.strip()[:500])
        _state({"sync_problem": "push failed on %s: %s" % (datetime.date.today().isoformat(), out.strip()[:160])})
        return False
    return True


def dirty(root, paths=None):
    args = ["status", "--porcelain"] + (["--"] + list(paths) if paths else [])
    code, out = _git(root, *args)
    return code == 0 and bool(out.strip())
