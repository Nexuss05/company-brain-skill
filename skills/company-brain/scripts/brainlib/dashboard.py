"""Static HTML dashboard: one self-contained file, data embedded, no network requests.

`brain.py dashboard` writes _dashboard/index.html (ignored by Git: it contains hours and workload).
The central MCP server serves the same page at /dashboard behind authentication.
"""
import json
import os

from . import health, lessons as lessons_mod, staffing
from .vault import days_between, today, write_text

UI = {
    "en": {
        "title": "Company Brain", "generated": "Generated", "theme": "Theme", "month": "Hours month",
        "active_projects": "Active projects", "people": "People", "overloaded": "Over capacity",
        "hours_month": "Confirmed hours", "issues": "Health issues", "errors": "errors", "warnings": "warnings",
        "portfolio": "Portfolio by phase", "portfolio_sub": "Active projects, grouped by phase. Health and next step from STATUS.md.",
        "load": "Team load", "load_sub": "Effective load this week: the higher of declared allocation and confirmed hours, plus other commitments.",
        "capacity": "Capacity", "hours_project": "Hours by project", "hours_person": "Hours by person",
        "hours_sub": "Confirmed worklog entries in the selected month.",
        "lessons_pending": "Lessons waiting for approval", "lessons_recent": "Recently approved practices",
        "health": "Health check", "health_sub": "From brain.py health: what is stale or inconsistent.",
        "table": "Table", "none": "Nothing here yet.", "no_projects": "No active projects. Create one with brain.py new-project.",
        "no_hours": "No confirmed hours in this month.", "stale": "stale", "pm": "PM", "next": "Next",
        "on_hold": "On hold", "closed": "Closed", "away": "Away", "over": "Over", "free": "free",
        "declared": "declared", "measured": "measured", "per_week": "/wk", "budget": "budget used",
        "h": "h", "id": "ID", "title_col": "Title", "author": "Author", "project": "Project", "created": "Created",
        "scope": "Scope", "level": "Level", "where": "Where", "message": "Issue", "fix": "Fix", "name": "Name",
        "value": "Value", "hours": "Hours", "load_col": "Load", "projects": "Projects",
        "health_green": "On track", "health_yellow": "At risk", "health_red": "Off track", "error": "Error", "warn": "Warning",
        "all_good": "All good: no issues found.", "updated": "updated",
    },
    "it": {
        "title": "Company Brain", "generated": "Generato", "theme": "Tema", "month": "Mese delle ore",
        "active_projects": "Progetti attivi", "people": "Persone", "overloaded": "Oltre capacità",
        "hours_month": "Ore confermate", "issues": "Problemi", "errors": "errori", "warnings": "avvisi",
        "portfolio": "Portfolio per fase", "portfolio_sub": "Progetti attivi raggruppati per fase. Salute e prossimo passo da STATUS.md.",
        "load": "Carico del team", "load_sub": "Carico effettivo della settimana: il maggiore tra allocazione dichiarata e ore confermate, più gli impegni fuori dai progetti.",
        "capacity": "Capacità", "hours_project": "Ore per progetto", "hours_person": "Ore per persona",
        "hours_sub": "Ore confermate nel mese selezionato.",
        "lessons_pending": "Lezioni in attesa di approvazione", "lessons_recent": "Pratiche approvate di recente",
        "health": "Controllo salute", "health_sub": "Da brain.py health: cosa è vecchio o incoerente.",
        "table": "Tabella", "none": "Ancora niente.", "no_projects": "Nessun progetto attivo. Creane uno con brain.py new-project.",
        "no_hours": "Nessuna ora confermata in questo mese.", "stale": "da aggiornare", "pm": "PM", "next": "Prossimo",
        "on_hold": "In pausa", "closed": "Chiusi", "away": "Assente", "over": "Oltre", "free": "libere",
        "declared": "dichiarato", "measured": "misurato", "per_week": "/sett", "budget": "budget usato",
        "h": "h", "id": "ID", "title_col": "Titolo", "author": "Autore", "project": "Progetto", "created": "Creata",
        "scope": "Livello", "level": "Tipo", "where": "Dove", "message": "Problema", "fix": "Come risolvere", "name": "Nome",
        "value": "Valore", "hours": "Ore", "load_col": "Carico", "projects": "Progetti",
        "health_green": "In linea", "health_yellow": "A rischio", "health_red": "Fuori strada", "error": "Errore", "warn": "Avviso",
        "all_good": "Tutto a posto: nessun problema.", "updated": "aggiornato",
    },
}


def collect(v, month=None):
    on = today()
    stale_days = int(v.cfg.get("stale_status_days") or 14)
    labels = v.phase_labels()
    hours_total = {}
    months = {}
    for e in v.worklog_entries():
        m = str(e.get("date", ""))[:7]
        h = float(e.get("minutes") or 0) / 60.0
        proj, person = e.get("project") or "?", e.get("person") or "?"
        hours_total[proj] = hours_total.get(proj, 0) + h
        bucket = months.setdefault(m, {"by_project": {}, "by_person": {}})
        bucket["by_project"][proj] = bucket["by_project"].get(proj, 0) + h
        bucket["by_person"][person] = bucket["by_person"].get(person, 0) + h
    for m in months.values():
        for k in ("by_project", "by_person"):
            m[k] = sorted(([name, round(h, 2)] for name, h in m[k].items()), key=lambda x: -x[1])
    projects = []
    for p in v.projects():
        age = days_between(p.get("updated"), on)
        budget = p.get("budget_hours")
        projects.append({
            "code": p.id, "name": p.get("name", p.id), "client": p.get("client", ""), "type": p.get("type", ""),
            "phase": p.get("phase", ""), "health": str(p.get("health") or ""), "pm": v.person_name(p.get("pm")),
            "next": p.get("next_step") or "", "updated": p.get("updated") or "", "stale": age is not None and age > stale_days,
            "target": p.get("target_date") or "", "budget": float(budget) if budget else None,
            "hours": round(hours_total.get(p.id, 0), 1),
        })
    load = []
    for r in staffing.load(v, on):
        load.append({"person": r["person"], "name": r["name"], "role": r["role"], "pct": r["effective_pct"],
                     "declared": r["declared_pct"], "measured_h": r["measured_h_week"], "free_h": r["free_h_week"],
                     "away": bool(r["unavailable"]), "over": bool(r["overloaded"]),
                     "projects": ["%s %g%%" % (x["project"], x["pct"]) for x in r["projects"]]})
    names = {p.id: p.get("name", p.id) for p in v.people()}
    pending, recent = [], []
    for l in v.lessons():
        row = {"id": l.id, "title": l.get("title", ""), "author": names.get(l.get("author"), l.get("author") or ""),
               "project": l.get("project") or "", "scope": l.get("scope", ""), "created": l.get("created") or "",
               "approved": l.get("approved") or "", "do": lessons_mod.summary(l)}
        if row["scope"] == "candidate":
            pending.append(row)
        elif row["scope"] in lessons_mod.APPROVED:
            recent.append(row)
    recent.sort(key=lambda r: str(r["approved"]), reverse=True)
    issues = health.check(v)
    month_list = sorted(months, reverse=True)
    sel = month or (on[:7] if on[:7] in months else (month_list[0] if month_list else on[:7]))
    return {
        "company": v.company, "language": v.language, "generated": on, "month": sel,
        "phases": [{"id": ph, "label": labels.get(ph, ph)} for ph in v.phases()],
        "phase_labels": labels, "projects": projects, "load": load, "months": months,
        "month_list": month_list or [sel], "pending": pending, "recent": recent[:10], "issues": issues[:80],
        "issue_counts": {"error": sum(1 for i in issues if i["level"] == "error"),
                         "warn": sum(1 for i in issues if i["level"] == "warn")},
        "people_count": len(v.people(active_only=True)),
        "people_names": {p.id: p.get("name", p.id) for p in v.people()},
    }


def build_html(v, month=None):
    data = collect(v, month)
    ui = UI.get(v.language, UI["en"])
    payload = json.dumps({"data": data, "ui": ui}, ensure_ascii=False, default=str).replace("</", "<\\/")
    return TEMPLATE.replace("__LANG__", v.language).replace("__TITLE__", _esc("%s · %s" % (ui["title"], v.company))) \
        .replace("__PAYLOAD__", payload)


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def write(v, out=None, month=None):
    out = out or v.p("_dashboard", "index.html")
    d = os.path.dirname(out)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    write_text(out, build_html(v, month))
    return out


TEMPLATE = r"""<!DOCTYPE html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>__TITLE__</title>
<style>
:root {
  color-scheme: light;
  --page: #f9f9f9; --surface-1: #ffffff; --text-primary: #191919; --text-secondary: #666666;
  --grid: #e7e7e7; --axis: #c2c2c2; --border: rgba(11,11,11,0.10); --wash: rgba(11,11,11,0.04);
  --series-1: #257de0; --series-1-wash: rgba(37,125,224,0.10);
  --good: #0aac23; --warning: #fbb315; --serious: #f18a59; --critical: #dc3c3d;
}
@media (prefers-color-scheme: dark) {
  :root:where(:not([data-theme="light"])) {
    color-scheme: dark;
    --page: #0b0b0b; --surface-1: #191919; --text-primary: #efefef; --text-secondary: #9c9c9c;
    --grid: #303030; --axis: #474747; --border: rgba(255,255,255,0.10); --wash: rgba(255,255,255,0.05);
    --series-1: #338ced; --series-1-wash: rgba(51,140,237,0.14);
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --page: #0b0b0b; --surface-1: #191919; --text-primary: #efefef; --text-secondary: #9c9c9c;
  --grid: #303030; --axis: #474747; --border: rgba(255,255,255,0.10); --wash: rgba(255,255,255,0.05);
  --series-1: #338ced; --series-1-wash: rgba(51,140,237,0.14);
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--page); color: var(--text-primary);
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
.wrap { max-width: 1280px; margin: 0 auto; padding: 24px 20px 48px; }
header { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 16px; }
h1 { font-size: 22px; font-weight: 600; margin: 0; letter-spacing: -0.01em; }
.sub { color: var(--text-secondary); font-size: 13px; margin: 2px 0 0; }
.filters { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; margin: 0 0 20px; }
label.ctl { display: inline-flex; gap: 8px; align-items: center; color: var(--text-secondary); font-size: 13px; }
select, button { font: inherit; color: var(--text-primary); background: var(--surface-1); border: 1px solid var(--border);
  border-radius: 8px; padding: 6px 10px; cursor: pointer; }
button:hover, select:hover { background: var(--wash); }
:focus-visible { outline: 2px solid var(--series-1); outline-offset: 2px; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 16px; }
.tile, .card { background: var(--surface-1); border: 1px solid var(--border); border-radius: 12px; }
.tile { padding: 14px 16px; }
.tile .lbl { color: var(--text-secondary); font-size: 13px; }
.tile .val { font-size: 28px; font-weight: 600; margin-top: 2px; }
.tile .note { color: var(--text-secondary); font-size: 12px; }
.card { padding: 16px 18px; margin-bottom: 16px; }
.card h2 { font-size: 15px; font-weight: 600; margin: 0; }
.card .sub { margin-bottom: 14px; }
.cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 16px; }
.cols > .card { margin-bottom: 0; }
.board { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(220px, 1fr); gap: 12px; overflow-x: auto; padding-bottom: 4px; }
.col h3 { font-size: 12px; font-weight: 600; color: var(--text-secondary); text-transform: uppercase; letter-spacing: .04em; margin: 0 0 8px; }
.col h3 span { font-weight: 400; }
.pcard { border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; background: var(--surface-1); }
.pcard .code { font: 11px/1.3 ui-monospace, SFMono-Regular, Menlo, monospace; color: var(--text-secondary); }
.pcard .nm { font-weight: 600; margin: 2px 0 6px; }
.pcard .meta { font-size: 12px; color: var(--text-secondary); display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.pcard .nx { font-size: 12px; color: var(--text-secondary); margin-top: 6px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.chip { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--text-primary); white-space: nowrap; }
.chip i { font-style: normal; font-size: 11px; line-height: 1; }
.muted { color: var(--text-secondary); }
.bars { position: relative; --label-w: 190px; --value-w: 110px; }
.cols .bars { --label-w: 170px; --value-w: 64px; }
.row { display: grid; grid-template-columns: var(--label-w) 1fr var(--value-w); gap: 12px; align-items: center; min-height: 32px;
  border-radius: 6px; cursor: default; }
.row:hover, .row:focus-visible { background: var(--wash); }
.row .rl { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; padding-left: 6px; }
.row .rl small { color: var(--text-secondary); margin-left: 6px; }
.track { position: relative; height: 32px; }
.bar { position: absolute; left: 0; top: 8px; height: 16px; background: var(--series-1); border-radius: 0 4px 4px 0; min-width: 2px; }
.row .rv { font-variant-numeric: tabular-nums; display: flex; gap: 8px; align-items: center; white-space: nowrap; }
.overlay { position: absolute; top: 0; bottom: 22px; left: calc(var(--label-w) + 12px); right: calc(var(--value-w) + 12px); pointer-events: none; }
.gl { position: absolute; top: 0; bottom: 0; width: 1px; background: var(--grid); }
.gl.base { background: var(--axis); }
.ref { position: absolute; top: -4px; bottom: 0; border-left: 1.5px dashed var(--text-secondary); }
.ref span { position: absolute; top: -18px; left: 4px; font-size: 11px; color: var(--text-secondary); white-space: nowrap; }
.ticks { position: relative; height: 22px; margin-left: calc(var(--label-w) + 12px); margin-right: calc(var(--value-w) + 12px); }
.ticks span { position: absolute; top: 4px; transform: translateX(-50%); font-size: 11px; color: var(--text-secondary); font-variant-numeric: tabular-nums; }
.bars.has-ref { padding-top: 18px; }
.bars .rows { position: relative; }
details { margin-top: 10px; }
summary { cursor: pointer; color: var(--text-secondary); font-size: 13px; width: max-content; }
table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }
th { text-align: left; font-weight: 600; color: var(--text-secondary); border-bottom: 1px solid var(--axis); padding: 6px 8px; }
td { border-bottom: 1px solid var(--grid); padding: 6px 8px; vertical-align: top; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
td.nw { white-space: nowrap; }
.empty { color: var(--text-secondary); padding: 8px 0; }
.foot { display: flex; gap: 16px; flex-wrap: wrap; color: var(--text-secondary); font-size: 12px; margin-top: 10px; }
#tip { position: fixed; z-index: 10; pointer-events: none; background: var(--surface-1); color: var(--text-primary);
  border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; font-size: 12px; box-shadow: 0 4px 16px rgba(0,0,0,.12);
  max-width: 300px; display: none; }
#tip strong { display: block; font-size: 15px; font-weight: 600; }
#tip .t2 { color: var(--text-secondary); }
@media (max-width: 640px) { .bars { --label-w: 110px; --value-w: 90px; } .cols { grid-template-columns: 1fr; } }
@media (forced-colors: active) { .bar { background: CanvasText; } }
</style>
</head>
<body>
<div class="wrap" id="app"></div>
<div id="tip" role="status" aria-live="polite"></div>
<script type="application/json" id="brain-data">__PAYLOAD__</script>
<script>
(function () {
  "use strict";
  var P = JSON.parse(document.getElementById("brain-data").textContent);
  var D = P.data, U = P.ui;
  var app = document.getElementById("app"), tip = document.getElementById("tip");
  var state = { month: D.month };

  function el(tag, attrs, kids) {
    var n = document.createElement(tag);
    if (attrs) for (var k in attrs) {
      if (k === "text") n.textContent = attrs[k];
      else if (k === "cls") n.className = attrs[k];
      else n.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c != null) n.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return n;
  }
  function fmt(x, d) { return Number(x).toLocaleString(D.language, { maximumFractionDigits: d == null ? 1 : d }); }
  var HEALTH = { green: ["●", "var(--good)", U.health_green], yellow: ["▲", "var(--warning)", U.health_yellow],
                 red: ["■", "var(--critical)", U.health_red] };
  function healthChip(h) {
    var s = HEALTH[h]; if (!s) return el("span", { cls: "chip muted", text: h || "—" });
    var i = el("i", { text: s[0], "aria-hidden": "true" }); i.style.color = s[1];
    return el("span", { cls: "chip" }, [i, s[2]]);
  }
  function statusChip(icon, color, label) {
    var i = el("i", { text: icon, "aria-hidden": "true" }); i.style.color = color;
    return el("span", { cls: "chip" }, [i, label]);
  }
  function card(title, sub, body) {
    return el("section", { cls: "card" }, [el("h2", { text: title }), sub ? el("p", { cls: "sub", text: sub }) : null].concat(body));
  }
  function table(headers, rows, numeric, nowrap) {
    var t = el("table"), tr = el("tr");
    headers.forEach(function (h, i) { tr.appendChild(el("th", { text: h, cls: numeric && numeric[i] ? "num" : "" })); });
    t.appendChild(el("thead", null, [tr]));
    var tb = el("tbody");
    rows.forEach(function (r) {
      var row = el("tr");
      r.forEach(function (c, i) {
        var td = el("td", { cls: (numeric && numeric[i] ? "num " : "") + (nowrap && nowrap[i] ? "nw" : "") });
        if (c instanceof Node) td.appendChild(c); else td.textContent = c == null ? "" : String(c);
        row.appendChild(td);
      });
      tb.appendChild(row);
    });
    t.appendChild(tb);
    return t;
  }
  function tableView(headers, rows, numeric) {
    return el("details", null, [el("summary", { text: U.table }), table(headers, rows, numeric)]);
  }

  // tooltip: value first, label second; same content on hover and keyboard focus
  function bindTip(node, lines) {
    function show(ev) {
      tip.textContent = "";
      tip.appendChild(el("strong", { text: lines[0] }));
      lines.slice(1).forEach(function (l, i) { tip.appendChild(el("div", { cls: i === 0 ? "" : "t2", text: l })); });
      tip.style.display = "block";
      var r = node.getBoundingClientRect();
      var x = ev && ev.clientX != null ? ev.clientX + 14 : r.left + r.width / 2;
      var y = ev && ev.clientY != null ? ev.clientY + 14 : r.bottom + 6;
      var tw = tip.offsetWidth, th = tip.offsetHeight;
      if (x + tw > window.innerWidth - 8) x = window.innerWidth - tw - 8;
      if (y + th > window.innerHeight - 8) y = (ev && ev.clientY != null ? ev.clientY : r.top) - th - 10;
      tip.style.left = x + "px"; tip.style.top = y + "px";
    }
    function hide() { tip.style.display = "none"; }
    node.addEventListener("pointermove", show);
    node.addEventListener("pointerleave", hide);
    node.addEventListener("focus", function () { show(null); });
    node.addEventListener("blur", hide);
    node.setAttribute("tabindex", "0");
    node.setAttribute("aria-label", lines.join(", "));
  }

  function niceMax(m) {
    var steps = [10, 20, 25, 50, 100, 150, 200, 250, 500, 1000, 2000, 5000];
    for (var i = 0; i < steps.length; i++) if (steps[i] >= m) return steps[i];
    return Math.ceil(m / 1000) * 1000;
  }

  // horizontal bar list; opts: max, ticks, ref {value,label}, unit
  function barList(items, opts) {
    var max = opts.max || Math.max.apply(null, items.map(function (x) { return x.value; }).concat([1]));
    var wrap = el("div", { cls: "bars" + (opts.ref ? " has-ref" : "") });
    var rows = el("div", { cls: "rows" });
    if (opts.ticks || opts.ref) {
      var ov = el("div", { cls: "overlay" });
      ov.style.bottom = "0";
      (opts.ticks || []).forEach(function (t) {
        var g = el("div", { cls: "gl" + (t === 0 ? " base" : "") }); g.style.left = (t / max * 100) + "%"; ov.appendChild(g);
      });
      if (opts.ref) {
        var r = el("div", { cls: "ref" }, [el("span", { text: opts.ref.label })]);
        r.style.left = (opts.ref.value / max * 100) + "%"; ov.appendChild(r);
      }
      rows.appendChild(ov);
    }
    items.forEach(function (it) {
      var bar = el("div", { cls: "bar" });
      bar.style.width = it.value > 0 ? Math.min(100, it.value / max * 100) + "%" : "0";
      if (!(it.value > 0)) bar.style.minWidth = "0";
      var label = el("div", { cls: "rl", title: it.label }, [it.label, it.small ? el("small", { text: it.small }) : null]);
      var val = el("div", { cls: "rv" }, [it.valueText].concat(it.extra || []));
      var row = el("div", { cls: "row" }, [label, el("div", { cls: "track" }, [bar]), val]);
      bindTip(row, it.tip);
      rows.appendChild(row);
    });
    wrap.appendChild(rows);
    if (opts.ticks) {
      var tk = el("div", { cls: "ticks" });
      opts.ticks.forEach(function (t) { var s = el("span", { text: fmt(t, 0) + (opts.unit || "") }); s.style.left = (t / max * 100) + "%"; tk.appendChild(s); });
      wrap.appendChild(tk);
    }
    return wrap;
  }

  function render() {
    app.textContent = "";
    var month = D.months[state.month] || { by_project: [], by_person: [] };
    var active = D.projects.filter(function (p) { return p.phase !== "closed" && p.phase !== "on-hold"; });
    var monthHours = month.by_project.reduce(function (a, x) { return a + x[1]; }, 0);

    // header + filters (one row, above everything they scope)
    var themeBtn = el("button", { type: "button", text: U.theme });
    themeBtn.addEventListener("click", function () {
      var root = document.documentElement;
      var dark = root.getAttribute("data-theme") ? root.getAttribute("data-theme") === "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches;
      root.setAttribute("data-theme", dark ? "light" : "dark");
    });
    app.appendChild(el("header", null, [
      el("div", null, [el("h1", { text: D.company }), el("p", { cls: "sub", text: U.title + " · " + U.generated + " " + D.generated })]),
      themeBtn]));
    var sel = el("select", { "aria-label": U.month });
    D.month_list.forEach(function (m) { var o = el("option", { value: m, text: m }); if (m === state.month) o.selected = true; sel.appendChild(o); });
    sel.addEventListener("change", function () { state.month = sel.value; render(); });
    app.appendChild(el("div", { cls: "filters" }, [el("label", { cls: "ctl" }, [U.month, sel])]));

    // stat tiles
    var over = D.load.filter(function (r) { return r.over; }).length;
    function tile(lbl, val, note) { return el("div", { cls: "tile" }, [el("div", { cls: "lbl", text: lbl }), el("div", { cls: "val", text: val }), note ? el("div", { cls: "note", text: note }) : null]); }
    app.appendChild(el("div", { cls: "tiles" }, [
      tile(U.active_projects, fmt(active.length, 0)),
      tile(U.people, fmt(D.people_count, 0)),
      tile(U.overloaded, fmt(over, 0)),
      tile(U.hours_month, fmt(monthHours) + " " + U.h, state.month),
      tile(U.issues, fmt(D.issue_counts.error + D.issue_counts.warn, 0), D.issue_counts.error + " " + U.errors + " · " + D.issue_counts.warn + " " + U.warnings)
    ]));

    // portfolio board
    var body;
    if (!active.length) body = [el("p", { cls: "empty", text: U.no_projects })];
    else {
      var board = el("div", { cls: "board" });
      D.phases.forEach(function (ph) {
        if (ph.id === "closed" || ph.id === "on-hold") return;
        var list = active.filter(function (p) { return p.phase === ph.id; });
        if (!list.length) return;
        var col = el("div", { cls: "col" }, [el("h3", null, [ph.label + " ", el("span", { text: "· " + list.length })])]);
        list.forEach(function (p) {
          var meta = el("div", { cls: "meta" }, [healthChip(p.health), el("span", { text: U.pm + " " + (p.pm || "—") })]);
          if (p.stale) meta.appendChild(statusChip("▲", "var(--serious)", U.stale));
          col.appendChild(el("div", { cls: "pcard" }, [el("div", { cls: "code", text: p.code }), el("div", { cls: "nm", text: p.name }), meta,
            p.next ? el("div", { cls: "nx", text: U.next + ": " + p.next }) : null]));
        });
        board.appendChild(col);
      });
      var others = active.filter(function (p) { return !D.phases.some(function (ph) { return ph.id === p.phase; }); });
      if (others.length) {
        var oc = el("div", { cls: "col" }, [el("h3", { text: "? · " + others.length })]);
        others.forEach(function (p) { oc.appendChild(el("div", { cls: "pcard" }, [el("div", { cls: "code", text: p.code }), el("div", { cls: "nm", text: p.name }), el("div", { cls: "meta" }, [healthChip(p.health), el("span", { text: p.phase || "—" })])])); });
        board.appendChild(oc);
      }
      var held = D.projects.filter(function (p) { return p.phase === "on-hold"; }).length;
      var closed = D.projects.filter(function (p) { return p.phase === "closed"; }).length;
      body = [board, el("div", { cls: "foot" }, [el("span", { text: U.on_hold + ": " + held }), el("span", { text: U.closed + ": " + closed })]),
        tableView([U.project, U.name, "Phase", "Health", U.pm, U.next, U.updated, U.hours],
          active.map(function (p) { return [p.code, p.name, D.phase_labels[p.phase] || p.phase, HEALTH[p.health] ? HEALTH[p.health][2] : p.health, p.pm, p.next, p.updated + (p.stale ? " (" + U.stale + ")" : ""), fmt(p.hours)]; }),
          [0, 0, 0, 0, 0, 0, 0, 1])];
    }
    app.appendChild(card(U.portfolio, U.portfolio_sub, body));

    // team load
    if (D.load.length) {
      var maxLoad = niceMax(Math.max(110, Math.max.apply(null, D.load.map(function (r) { return r.pct; })) * 1.05));
      var ticks = []; for (var t = 0; t <= maxLoad; t += (maxLoad > 150 ? 50 : 25)) ticks.push(t);
      var items = D.load.map(function (r) {
        var extra = [];
        if (r.away) extra.push(statusChip("■", "var(--text-secondary)", U.away));
        else if (r.over) extra.push(statusChip("▲", "var(--critical)", U.over));
        return { label: r.name, small: r.role, value: r.pct, valueText: fmt(r.pct, 0) + "%", extra: extra,
          tip: [fmt(r.pct, 0) + "%", r.name + (r.role ? " · " + r.role : ""),
                U.declared + " " + fmt(r.declared, 0) + "% · " + U.measured + " " + fmt(r.measured_h) + U.h + U.per_week,
                fmt(r.free_h) + U.h + " " + U.free + U.per_week + (r.away ? " · " + U.away : ""),
                r.projects.join(", ") || "—"] };
      });
      app.appendChild(card(U.load, U.load_sub, [barList(items, { max: maxLoad, ticks: ticks, unit: "%", ref: { value: 100, label: U.capacity + " 100%" } }),
        tableView([U.name, U.load_col, U.declared, U.measured + " " + U.h + U.per_week, U.free + " " + U.h + U.per_week, U.projects],
          D.load.map(function (r) { return [r.name + (r.away ? " (" + U.away + ")" : ""), fmt(r.pct, 0) + "%", fmt(r.declared, 0) + "%", fmt(r.measured_h), fmt(r.free_h), r.projects.join(", ")]; }),
          [0, 1, 1, 1, 1, 0])]));
    }

    // hours
    var budgets = {}; D.projects.forEach(function (p) { budgets[p.code] = p; });
    function hoursCard(title, rows, isProject) {
      if (!rows.length) return card(title, U.hours_sub, [el("p", { cls: "empty", text: U.no_hours })]);
      var items = rows.map(function (r) {
        var p = isProject ? budgets[r[0]] : null;
        var tipLines = [fmt(r[1]) + " " + U.h, (p ? p.name + " · " : "") + r[0] + " · " + state.month];
        if (p && p.budget) tipLines.push(U.budget + ": " + fmt(p.hours / p.budget * 100, 0) + "% (" + fmt(p.hours) + " / " + fmt(p.budget, 0) + " " + U.h + ")");
        var nm = isProject ? (p ? p.name : r[0]) : (D.people_names[r[0]] || r[0]);
        if (!isProject) tipLines[1] = nm + " · " + state.month;
        return { label: nm, small: isProject && p ? r[0] : "", value: r[1], valueText: fmt(r[1]) + " " + U.h, tip: tipLines };
      });
      var hdr = isProject ? [U.project, U.hours, U.budget] : [U.name, U.hours];
      var trows = rows.map(function (r) {
        var p = isProject ? budgets[r[0]] : null;
        return isProject ? [(p ? p.name + " · " : "") + r[0], fmt(r[1]), p && p.budget ? fmt(p.hours / p.budget * 100, 0) + "%" : "—"] : [D.people_names[r[0]] || r[0], fmt(r[1])];
      });
      return card(title, U.hours_sub, [barList(items, {}), tableView(hdr, trows, isProject ? [0, 1, 1] : [0, 1])]);
    }
    app.appendChild(el("div", { cls: "cols" }, [hoursCard(U.hours_project, month.by_project, true), hoursCard(U.hours_person, month.by_person, false)]));
    app.appendChild(el("div", { style: "height:16px" }));

    // lessons
    app.appendChild(el("div", { cls: "cols" }, [
      card(U.lessons_pending, null, [D.pending.length ? table([U.id, U.title_col, U.author, U.project, U.created],
        D.pending.map(function (l) { return [l.id, l.title, l.author, l.project, l.created]; }), null, [1, 0, 0, 0, 1]) : el("p", { cls: "empty", text: U.none })]),
      card(U.lessons_recent, null, [D.recent.length ? table([U.id, U.title_col, U.scope, U.author],
        D.recent.map(function (l) { return [l.id, l.title, l.scope, l.author]; }), null, [1, 0, 0, 0]) : el("p", { cls: "empty", text: U.none })])
    ]));
    app.appendChild(el("div", { style: "height:16px" }));

    // health
    app.appendChild(card(U.health, U.health_sub, [D.issues.length ? table([U.level, U.where, U.message, U.fix],
      D.issues.map(function (i) { return [i.level === "error" ? statusChip("■", "var(--critical)", U.error) : statusChip("▲", "var(--warning)", U.warn), i.where, i.message, i.fix]; }), null, [1, 0, 0, 0])
      : el("p", { cls: "empty", text: U.all_good })]));
  }
  render();
})();
</script>
</body>
</html>
"""
