"""End-to-end tests for the company-brain skill. Run: python3 -m unittest discover -s tests"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "company-brain", "scripts")
BRAIN = os.path.join(SCRIPTS, "brain.py")
MCP = os.path.join(SCRIPTS, "mcp_server.py")
sys.path.insert(0, SCRIPTS)

from brainlib import yamlish  # noqa: E402

TODAY = "2026-12-17"


def rd(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def wr(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Env:
    def __init__(self):
        self.tmp = tempfile.mkdtemp(prefix="brain-test-")
        self.home = os.path.join(self.tmp, "home")
        self.vault = os.path.join(self.tmp, "Company Brain")
        self.code = os.path.join(self.tmp, "code", "portal")
        os.makedirs(self.code)
        self.env = dict(os.environ, COMPANY_BRAIN_HOME=self.home, COMPANY_BRAIN_TODAY=TODAY,
                        CLAUDE_PROJECTS_DIR=os.path.join(self.tmp, "claude"),
                        CODEX_SESSIONS_DIR=os.path.join(self.tmp, "codex"),
                        TICKETING_USER="dev@example.com", TICKETING_TOKEN="test-token")
        self.env.pop("COMPANY_BRAIN_VAULT", None)
        self.env.pop("COMPANY_BRAIN_CONFIG", None)

    def run(self, *args, stdin=None, check=True, cwd=None):
        r = subprocess.run([sys.executable, BRAIN] + list(args), input=stdin, capture_output=True, encoding="utf-8",
                           env=self.env, cwd=cwd or self.tmp, timeout=60)
        if check and r.returncode != 0:
            raise AssertionError("brain.py %s failed (%s):\n%s\n%s" % (" ".join(args), r.returncode, r.stdout, r.stderr))
        return r

    def v(self, *args, **kw):
        return self.run("--vault", self.vault, *args, **kw)

    def read(self, rel):
        with open(os.path.join(self.vault, rel), encoding="utf-8") as f:
            return f.read()

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def seed(e, language="en", ticketing="jira", access=None):
    args = ["init", e.vault, "--company", "Example Software", "--language", language, "--ticketing", ticketing,
            "--site", "https://example.atlassian.net"]
    if access:
        args += ["--access", access]
    e.run(*args)
    e.v("setup", "--vault", e.vault, "--person", "dana-lee", "--map", "%s=EXAMPLE-PORTAL" % e.code)
    e.v("new-person", "Dana Lee", "--role", "Backend engineer", "--areas", "backend,devops", "--seniority", "senior",
        "--skills", "python:5,kubernetes:3")
    e.v("new-person", "Sam Park", "--role", "DevOps engineer", "--areas", "devops", "--skills", "kubernetes:4,terraform:4")
    e.v("new-person", "Alex Kim", "--role", "Delivery lead", "--areas", "pm", "--skills", "scrum:4", "--can-pm")
    e.v("new-client", "Example Corp", "--id", "example")
    e.v("new-project", "Portal", "--client", "example", "--type", "web-app", "--pm", "alex-kim", "--code", "EXAMPLE-PORTAL",
        "--team", "dana-lee:backend:80", "--team", "sam-park:devops:20", "--key", "PORTAL", "--phase", "development",
        "--repo", "git@bitbucket.org:example/portal.git")


class YamlTests(unittest.TestCase):
    def test_round_trip(self):
        src = {"a": 1, "b": "x: y #z", "c": [1, "two", {"k": "v"}], "d": {"e": None, "f": True},
               "team": [{"person": "dana", "pct": 50}], "empty": [], "date": "2026-12-17"}
        self.assertEqual(yamlish.loads(yamlish.dumps(src)), src)

    def test_block_scalars_and_comments(self):
        doc = "a: |\n  line one\n  line two\nb: [x, 'y z'] # comment\nc: \"q\"\n"
        d = yamlish.loads(doc)
        self.assertEqual(d["a"], "line one\nline two\n")
        self.assertEqual(d["b"], ["x", "y z"])
        self.assertEqual(d["c"], "q")


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()

    def tearDown(self):
        self.e.cleanup()

    def test_init_both_languages(self):
        for lang in ("en", "it"):
            target = os.path.join(self.e.tmp, "v-" + lang)
            self.e.run("init", target, "--company", "Example", "--language", lang, "--ticketing", "linear")
            for rel in ("CLAUDE.md", "AGENTS.md", "INDEX.md", "brain.yaml", "integrations/ticketing.yaml",
                        "company/phases.yaml", "company/rules.md", "playbooks/web-app.md",
                        "_system/scripts/brain.py", "_system/scripts/mcp_server.py", "_system/guides/ticketing/linear.md",
                        "_system/templates/project-status.md"):
                self.assertTrue(os.path.exists(os.path.join(target, rel)), "%s missing in %s" % (rel, lang))
            for base, dirs, files in os.walk(target):
                if "_system" in base.split(os.sep):
                    continue
                for f in files:
                    if f.endswith((".md", ".yaml")):
                        self.assertNotIn("{{", rd(os.path.join(base, f)), "placeholder left in %s" % os.path.join(base, f))
            cfg = yamlish.loads(rd(os.path.join(target, "brain.yaml")))
            self.assertEqual(cfg["language"], lang)
            self.assertEqual(yamlish.loads(rd(os.path.join(target, "company", "phases.yaml")))["phases"][0]["id"], "discovery")
        r = self.e.run("init", os.path.join(self.e.tmp, "v-en"), "--company", "X", check=False)
        self.assertNotEqual(r.returncode, 0, "init must refuse an existing vault")

    def test_notes_digest_and_log(self):
        seed(self.e)
        r = self.e.v("new-client", "Example Corp S.p.A.", check=False)
        self.assertNotEqual(r.returncode, 0, "similar client name must be refused without --force")
        out = self.e.v("log", "EXAMPLE-PORTAL", "Kick-off with the client", "--ticket", "PORTAL-1").stdout
        self.assertIn("dana-lee · PORTAL-1 · Kick-off", out)
        self.assertIn("Kick-off with the client", self.e.read("projects/EXAMPLE-PORTAL/LOG.md"))
        roster = self.e.read("people/_roster.md")
        self.assertIn("Dana Lee", roster)
        self.assertIn("80%", roster)
        self.assertIn("EXAMPLE-PORTAL", self.e.read("projects/_portfolio.md"))
        self.assertIn("kubernetes", self.e.read("people/_skills-matrix.md"))
        self.assertIn("EXAMPLE-PORTAL", self.e.read("clients/_index.md"))
        self.assertIn("EXAMPLE-PORTAL", self.e.read("people/dana-lee.md"))
        status = json.loads(self.e.v("status", "EXAMPLE-PORTAL", "--json").stdout)
        self.assertEqual(status["status"]["pm"], "alex-kim")
        self.e.v("decision", "EXAMPLE-PORTAL", "Use PostgreSQL")
        self.assertTrue(os.path.exists(os.path.join(self.e.vault, "projects", "EXAMPLE-PORTAL", "decisions", "ADR-0001-use-postgresql.md")))

    def test_foreign_line_endings_and_bom(self):
        """Notes saved by Windows editors (CRLF, UTF-8 BOM) read the same as Unix ones."""
        seed(self.e)
        status = os.path.join(self.e.vault, "projects", "EXAMPLE-PORTAL", "STATUS.md")
        text = rd(status)
        with open(status, "wb") as f:
            f.write(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode("utf-8"))
        st = json.loads(self.e.v("status", "EXAMPLE-PORTAL", "--json").stdout)
        self.assertEqual(st["status"]["pm"], "alex-kim")
        self.e.v("log", "EXAMPLE-PORTAL", "Città, perché, naïve — ünïcode")
        self.assertIn("Città, perché, naïve — ünïcode", self.e.read("projects/EXAMPLE-PORTAL/LOG.md"))
        with open(os.path.join(self.e.vault, "projects", "EXAMPLE-PORTAL", "LOG.md"), "rb") as f:
            self.assertNotIn(b"\r\n", f.read(), "the brain always writes LF")
        self.assertIn("eol=lf", self.e.read(".gitattributes"))

    def test_import_csv(self):
        self.e.run("init", self.e.vault, "--company", "Example")
        csv_path = os.path.join(self.e.tmp, "people.csv")
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write("name,role,areas,seniority,skills,capacity_h_week,can_pm\n"
                    "Jo Rivera,QA engineer,qa,mid,playwright:4;cypress:3,32,no\n"
                    "Kai Moreno,Tech lead,backend|devops,lead,go:5;kubernetes:4,40,yes\n")
        self.e.v("import", "people", csv_path)
        card = self.e.read("people/jo-rivera.md")
        self.assertIn("playwright: 4", card)
        self.assertIn("capacity_h_week: 32", card)
        self.assertIn("can_pm: true", self.e.read("people/kai-moreno.md"))

    def test_staffing(self):
        seed(self.e)
        load = json.loads(self.e.v("staffing", "load", "--json").stdout)
        by = {r["person"]: r for r in load}
        self.assertEqual(by["dana-lee"]["declared_pct"], 80)
        self.assertEqual(by["alex-kim"]["effective_pct"], 0)
        self.assertEqual(load[0]["person"], "alex-kim")  # lightest first
        res = json.loads(self.e.v("staffing", "suggest", "--skills", "kubernetes:3,terraform:3", "--hours", "16", "--json").stdout)
        self.assertEqual(res[0]["person"], "sam-park")
        self.assertTrue(any("terraform" in r for r in res[0]["reasons"]))
        extra = json.loads(self.e.v("staffing", "load", "--extra-load", "sam-park=20", "--json").stdout)
        self.assertEqual({r["person"]: r for r in extra}["sam-park"]["effective_pct"], 70)
        who = json.loads(self.e.v("staffing", "who-knows", "kubernetes", "--json").stdout)
        self.assertEqual(who[0]["person"], "sam-park")

    def test_lessons(self):
        seed(self.e)
        self.e.v("lesson", "add", "Rotate refresh tokens on every use", "--project", "EXAMPLE-PORTAL", "--skills", "oauth",
                 "--evidence", "PR #88", "--do", "Invalidate the used refresh token", "--author", "dana-lee")
        lesson = self.e.read("lessons/L-0001-rotate-refresh-tokens-on-every-use.md")
        self.assertIn('evidence: ["PR #88"]', lesson)
        self.assertIn("scope: candidate", lesson)
        self.e.v("lesson", "promote", "L-0001", "--to", "playbook")
        self.assertIn("Rotate refresh tokens on every use", self.e.read("playbooks/web-app.md"))
        ctx = json.loads(self.e.v("lesson", "for", "--project", "EXAMPLE-PORTAL", "--json").stdout)
        self.assertEqual(ctx[0]["id"], "L-0001")
        who = json.loads(self.e.v("staffing", "who-knows", "oauth", "--json").stdout)
        self.assertEqual(who[0]["person"], "dana-lee")

    def test_handover(self):
        seed(self.e)
        r = self.e.v("handover", "EXAMPLE-PORTAL", "--to", "sam-park")
        self.assertIn("can_pm: false", r.stdout)
        status = yamlish.loads(self.e.read("projects/EXAMPLE-PORTAL/STATUS.md").split("---")[1])
        self.assertEqual(status["pm"], "sam-park")
        self.assertEqual(status["pm_history"][0]["person"], "alex-kim")
        self.assertTrue(status["pm_history"][0]["to"])
        self.assertEqual(status["pm_history"][-1], {"person": "sam-park", "from": TODAY})
        note = self.e.read("projects/EXAMPLE-PORTAL/HANDOVER-%s.md" % TODAY)
        self.assertIn("Phase / health", note)
        self.assertIn("PM handover", self.e.read("projects/EXAMPLE-PORTAL/LOG.md"))

    def test_health(self):
        seed(self.e)
        path = os.path.join(self.e.vault, "people", "sam-park.md")
        text = rd(path).replace("active: true", "active: true\nsalary: 1", 1)
        wr(path, text)
        r = self.e.v("health", "--json", check=False)
        issues = json.loads(r.stdout)
        self.assertTrue(any(i["level"] == "error" and "salary" in i["message"] for i in issues))

    def test_update_keeps_company_data(self):
        seed(self.e)
        rules = os.path.join(self.e.vault, "company", "rules.md")
        with open(rules, "a", encoding="utf-8") as f:
            f.write("\nOur own rule.\n")
        claude = os.path.join(self.e.vault, "CLAUDE.md")
        with open(claude, "a", encoding="utf-8") as f:
            f.write("\nlocal edit\n")
        self.e.v("update")
        self.assertIn("Our own rule.", self.e.read("company/rules.md"))
        self.assertNotIn("local edit", self.e.read("CLAUDE.md"))
        r = subprocess.run([sys.executable, os.path.join(self.e.vault, "_system", "scripts", "brain.py"), "--vault", self.e.vault,
                            "update"], capture_output=True, encoding="utf-8", env=self.e.env)
        self.assertNotEqual(r.returncode, 0, "the vault copy must refuse update")
        r = subprocess.run([sys.executable, os.path.join(self.e.vault, "_system", "scripts", "brain.py"), "--vault", self.e.vault,
                            "status"], capture_output=True, encoding="utf-8", env=self.e.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("EXAMPLE-PORTAL", r.stdout)


class WorklogAndHooksTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        seed(self.e, access="rest")

    def tearDown(self):
        self.e.cleanup()

    def _transcript(self):
        d = os.path.join(self.e.env["CLAUDE_PROJECTS_DIR"], "proj")
        os.makedirs(d, exist_ok=True)
        lines = []

        def ev(t, user=None, tool=None, branch="feature/PORTAL-42-login"):
            o = {"type": "user" if user else "assistant", "timestamp": "%sT%s:00.000Z" % (TODAY, t), "cwd": self.e.code,
                 "gitBranch": branch, "sessionId": "s-1"}
            if user:
                o["message"] = {"role": "user", "content": user}
            else:
                content = [{"type": "text", "text": "ok"}]
                if tool:
                    content.append({"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(self.e.code, tool)}})
                o["message"] = {"role": "assistant", "content": content}
            lines.append(json.dumps(o))
        ev("08:00", user="SECRET-PROMPT-TEXT please fix PORTAL-7")
        for m in range(2, 50, 4):
            ev("08:%02d" % m, tool="src/auth.py")
        ev("10:00", user="other task")          # after a 70-minute pause: not counted
        for m in range(3, 30, 5):
            ev("10:%02d" % m, branch="main")
        path = os.path.join(d, "s-1.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return path

    def test_worklog_flow(self):
        tp = self._transcript()
        self.e.v("worklog", "collect")
        for base, _, files in os.walk(os.path.join(self.e.home, "sessions")):
            for f in files:
                self.assertNotIn("SECRET-PROMPT-TEXT", rd(os.path.join(base, f)))
        d = json.loads(self.e.v("worklog", "draft", "--json").stdout)
        entries = {(x["project"], x["ticket"]): x for x in d["entries"]}
        self.assertIn(("EXAMPLE-PORTAL", "PORTAL-42"), entries)
        self.assertEqual(entries[("EXAMPLE-PORTAL", "PORTAL-42")]["minutes"], 60)   # 46-47 min rounded up to 15
        self.assertEqual(entries[("EXAMPLE-PORTAL", None)]["minutes"], 30)           # 25 min on main
        self.e.v("worklog", "add", "--project", "EXAMPLE-PORTAL", "--minutes", "30", "--ticket", "PORTAL-42", "--note", "Call")
        self.e.v("worklog", "draft", "--set", "1", "--minutes", "45")
        self.e.v("worklog", "confirm")
        month = os.path.join(self.e.vault, "worklog", TODAY[:7], "dana-lee.jsonl")
        rows = [json.loads(l) for l in rd(month).splitlines()]
        self.assertEqual(sum(r["minutes"] for r in rows), 45 + 60 + 30)
        shown = json.loads(self.e.v("worklog", "push", "--dry-run").stdout.split("\n", 1)[1])
        self.assertTrue(all(s["url"].endswith("/rest/api/3/issue/PORTAL-42/worklog") for s in shown))
        self.assertTrue(all(s["headers"]["Authorization"] == "***" for s in shown))
        ids = ",".join(r["id"] for r in rows if r["ticket"])
        self.e.v("worklog", "mark-pushed", "--date", TODAY, "--ids", ids)
        rep = json.loads(self.e.v("report", "--json").stdout)
        self.assertEqual(rep["total_hours"], 2.25)
        self.assertEqual(rep["unpushed"], 1)
        r = self.e.v("worklog", "confirm", check=False)
        self.assertNotEqual(r.returncode, 0, "confirm must refuse a day with pushed entries without --force")
        # the same session through the Stop hook
        self.e.run("hook", "stop", stdin=json.dumps({"transcript_path": tp, "session_id": "s-1"}))

    def test_hooks(self):
        out = self.e.run("hook", "session-start", stdin=json.dumps({"cwd": self.e.code})).stdout
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("EXAMPLE-PORTAL", ctx)
        self.assertIn("Dana Lee", ctx)
        self.assertEqual(self.e.run("hook", "session-start", stdin=json.dumps({"cwd": self.e.tmp})).stdout.strip(), "")
        guard = lambda rel: self.e.run("hook", "pre-tool", stdin=json.dumps({"tool_input": {"file_path": os.path.join(self.e.vault, rel)}})).stdout
        self.assertEqual(guard("brain.yaml").strip(), "")   # no admins yet: allowed
        cfg = os.path.join(self.e.vault, "brain.yaml")
        text = rd(cfg)
        wr(cfg, re.sub(r"^admins: \[\]", "admins: [alex-kim]", text, flags=re.M))
        denied = json.loads(guard("company/rules.md"))
        self.assertEqual(denied["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(guard("projects/EXAMPLE-PORTAL/STATUS.md").strip(), "")
        self.assertEqual(self.e.run("hook", "stop", stdin="not json").returncode, 0)

    def test_dashboard(self):
        path = self.e.v("dashboard").stdout.split(": ", 1)[1].strip()
        html = rd(path)
        m = re.search(r'<script type="application/json" id="brain-data">(.*?)</script>', html, re.S)
        data = json.loads(m.group(1))
        self.assertEqual(data["data"]["company"], "Example Software")
        self.assertEqual(len(data["data"]["projects"]), 1)
        self.assertNotIn("http://", html.replace("http://www.w3.org", ""))


class McpTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        seed(self.e)

    def tearDown(self):
        self.e.cleanup()

    def test_stdio(self):
        msgs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                                          "clientInfo": {"name": "t", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "project_status", "arguments": {"code": "EXAMPLE-PORTAL"}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "read_note", "arguments": {"path": "../../etc/passwd"}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "find_people", "arguments": {"skills": {"terraform": 3}}}},
            {"jsonrpc": "2.0", "id": 6, "method": "nope"},
        ]
        r = subprocess.run([sys.executable, MCP, "--vault", self.e.vault], input="\n".join(json.dumps(m) for m in msgs),
                           capture_output=True, encoding="utf-8", env=self.e.env, timeout=60)
        out = {o["id"]: o for o in (json.loads(l) for l in r.stdout.splitlines() if l.strip())}
        self.assertEqual(set(out), {1, 2, 3, 4, 5, 6})
        self.assertEqual(out[1]["result"]["protocolVersion"], "2025-06-18")
        names = [t["name"] for t in out[2]["result"]["tools"]]
        self.assertIn("brain_overview", names)
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in out[2]["result"]["tools"]))
        self.assertIn("alex-kim", out[3]["result"]["content"][0]["text"])
        self.assertTrue(out[4]["result"]["isError"])
        self.assertIn("sam-park", out[5]["result"]["content"][0]["text"])
        self.assertEqual(out[6]["error"]["code"], -32601)

    def test_http_requires_token(self):
        env = dict(self.e.env)
        env.pop("BRAIN_MCP_TOKEN", None)
        r = subprocess.run([sys.executable, MCP, "--vault", self.e.vault, "--http", "--port", "0"], capture_output=True,
                           text=True, env=env, timeout=30)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("BRAIN_MCP_TOKEN", r.stderr)


if __name__ == "__main__":
    unittest.main()
