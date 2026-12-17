"""Allocation, workload and staffing suggestions. Transparent scores: every number has a reason."""
import datetime

from .vault import ACTIVE_EXCLUDED, parse_date, slugify, today


def _active_on(entry, on):
    d = parse_date(on)
    f = parse_date(entry.get("from"))
    u = parse_date(entry.get("until") or entry.get("to"))
    return (f is None or f <= d) and (u is None or d <= u)


def allocations(v, on=None):
    """{person_id: [{project, pct, role}]} for active projects on a date (team entries in STATUS.md)."""
    on = on or today()
    out = {}
    for p in v.projects():
        if str(p.get("phase", "")) in ACTIVE_EXCLUDED:
            continue
        for m in (p.get("team") or []):
            if not isinstance(m, dict) or not m.get("person"):
                continue
            if not _active_on(m, on):
                continue
            pid = str(m["person"]).lower()
            try:
                pct = float(m.get("pct") or 0)
            except (TypeError, ValueError):
                pct = 0.0
            out.setdefault(pid, []).append({"project": p.id, "pct": pct, "role": m.get("role") or ""})
    return out


def is_unavailable(person, on):
    for u in (person.get("unavailable") or []):
        if isinstance(u, dict) and _active_on({"from": u.get("from"), "until": u.get("until") or u.get("to")}, on):
            return True
    return False


def measured_hours(v, person_id, on=None, window_days=None):
    """Confirmed worklog hours per week over the window before `on`."""
    on_d = parse_date(on or today())
    window = int(window_days or (v.cfg.get("staffing") or {}).get("window_days") or 14)
    start = on_d - datetime.timedelta(days=window)
    months = sorted({(start + datetime.timedelta(days=i)).strftime("%Y-%m") for i in range(window + 1)})
    total = 0.0
    for m in months:
        for e in v.worklog_entries(month=m, person=person_id):
            d = parse_date(e.get("date"))
            if d and start < d <= on_d:
                total += float(e.get("minutes") or 0) / 60.0
    return total / (window / 7.0) if window else 0.0


def load(v, on=None, extra_load=None):
    """One row per active person: declared allocation, measured hours, free hours."""
    on = on or today()
    allocs = allocations(v, on)
    extra_load = extra_load or {}
    rows = []
    for p in v.people(active_only=True):
        pid = p.id.lower()
        cap = float(p.get("capacity_h_week") or 40)
        projects = allocs.get(pid, [])
        declared = sum(a["pct"] for a in projects) + float(p.get("other_load_pct") or 0)
        measured_h = measured_hours(v, pid, on)
        measured_pct = (measured_h / cap * 100.0) if cap else 0.0
        extra_pct = (float(extra_load.get(pid, 0)) / cap * 100.0) if cap else 0.0
        effective = max(declared, measured_pct) + extra_pct
        away = is_unavailable(p, on)
        free_h = 0.0 if away else max(0.0, cap * (100.0 - effective) / 100.0)
        rows.append({
            "person": pid, "name": p.get("name", pid), "role": p.get("role", ""), "capacity": cap,
            "declared_pct": round(declared, 1), "measured_h_week": round(measured_h, 1),
            "measured_pct": round(measured_pct, 1), "effective_pct": round(effective, 1),
            "free_h_week": round(free_h, 1), "projects": projects, "unavailable": away,
            "overloaded": effective > 100.0,
        })
    rows.sort(key=lambda r: (-r["free_h_week"], r["name"]))
    return rows


def _person_history(v, pid):
    """Projects a person worked on (team or PM, any time)."""
    out = []
    for p in v.projects():
        roles = []
        for m in (p.get("team") or []):
            if isinstance(m, dict) and str(m.get("person", "")).lower() == pid:
                roles.append(m.get("role") or "team")
        for h in (p.get("pm_history") or []):
            if isinstance(h, dict) and str(h.get("person", "")).lower() == pid:
                roles.append("pm")
        if str(p.get("pm", "")).lower() == pid and "pm" not in roles:
            roles.append("pm")
        if roles:
            out.append((p, roles))
    return out


def evidence(v, pid):
    """{skill: bonus} from approved lessons and past project stacks (capped at +1)."""
    bonus = {}
    for l in v.lessons():
        if str(l.get("author", "")).lower() != pid:
            continue
        if str(l.get("scope", "")) not in ("project", "playbook", "company"):
            continue
        for s in (l.get("skills") or []):
            s = slugify(s)
            bonus[s] = bonus.get(s, 0) + 0.5
    for p, _roles in _person_history(v, pid):
        for s in (p.get("stack") or []):
            s = slugify(s)
            bonus[s] = bonus.get(s, 0) + 0.25
    return {k: min(1.0, b) for k, b in bonus.items()}


def effective_skills(v, person):
    declared = {slugify(k): float(val or 0) for k, val in (person.get("skills") or {}).items()}
    ev = evidence(v, person.id.lower())
    out = {}
    for s in set(declared) | set(ev):
        d = declared.get(s, 0.0)
        b = ev.get(s, 0.0)
        out[s] = {"declared": d, "evidence": b, "level": min(5.0, d + b) if d else min(2.0, b * 2)}
    return out


def suggest(v, required, hours=None, project=None, on=None, extra_load=None, include_all=False, limit=10):
    """Rank active people for a need. required = {skill: min_level}."""
    on = on or today()
    weights = (v.cfg.get("staffing") or {}).get("weights") or {}
    w_s = float(weights.get("skills", 0.5))
    w_a = float(weights.get("availability", 0.3))
    w_e = float(weights.get("experience", 0.2))
    tot_w = (w_s + w_a + w_e) or 1.0
    target = v.project(project) if project else None
    loads = {r["person"]: r for r in load(v, on, extra_load)}
    results = []
    for person in v.people(active_only=True):
        pid = person.id.lower()
        lr = loads.get(pid)
        if lr is None:
            continue
        skills = effective_skills(v, person)
        reasons = []
        # skills
        if required:
            parts = []
            for s, req in required.items():
                s = slugify(s)
                lvl = skills.get(s, {}).get("level", 0.0)
                parts.append(min(lvl / float(req or 3), 1.25) / 1.25 if lvl else 0.0)
                info = skills.get(s)
                if info:
                    txt = "%s %g" % (s, info["declared"]) if info["declared"] else "%s ~%g" % (s, info["level"])
                    if info["evidence"] and info["declared"]:
                        txt += " (+%g)" % info["evidence"]
                    reasons.append(txt)
                else:
                    reasons.append("%s —" % s)
            skill_score = sum(parts) / len(parts)
            if any(p == 0 for p in parts):
                skill_score *= 0.5
        else:
            skill_score = 1.0
        # availability
        needed = float(hours) if hours else lr["capacity"] * 0.5
        avail_score = 0.0 if lr["unavailable"] else (min(lr["free_h_week"] / needed, 1.0) if needed else 1.0)
        reasons.append("%gh free/wk" % lr["free_h_week"] if not lr["unavailable"] else "unavailable on %s" % on)
        if lr["overloaded"]:
            reasons.append("over 100% loaded")
        # experience
        exp_score = 0.0
        already = False
        if target:
            hist = _person_history(v, pid)
            same = [p for p, _ in hist if p.id == target.id]
            same_client = [p for p, _ in hist if target.get("client") not in (None, "", "internal")
                           and p.get("client") == target.get("client") and p.id != target.id]
            same_type = [p for p, _ in hist if p.get("type") == target.get("type") and p.id != target.id]
            if same:
                exp_score = 1.0
                already = any(a["project"] == target.id for a in lr["projects"])
                reasons.append("already on this project" if already else "worked on this project before")
            if same_client:
                exp_score = max(exp_score, 0.6)
                reasons.append("knows client %s (%s)" % (target.get("client"), ", ".join(p.id for p in same_client[:2])))
            if same_type:
                exp_score = max(exp_score, min(0.8, 0.4 + 0.1 * len(same_type)))
                reasons.append("%d %s project(s)" % (len(same_type), target.get("type")))
        score = (w_s * skill_score + w_a * avail_score + w_e * exp_score) / tot_w
        if not include_all and required and skill_score < 0.5:
            continue
        results.append({
            "person": pid, "name": person.get("name", pid), "role": person.get("role", ""),
            "score": round(score, 3), "skills": round(skill_score, 2), "availability": round(avail_score, 2),
            "experience": round(exp_score, 2), "free_h_week": lr["free_h_week"], "already_on_project": already,
            "can_pm": bool(person.get("can_pm")), "reasons": reasons,
        })
    results.sort(key=lambda r: (-r["score"], r["name"]))
    return results[:limit] if limit else results


def who_knows(v, skill, min_level=1):
    s = slugify(skill)
    out = []
    for person in v.people(active_only=True):
        info = effective_skills(v, person).get(s)
        if info and info["level"] >= min_level:
            out.append({"person": person.id, "name": person.get("name", person.id), "level": info["level"],
                        "declared": info["declared"], "evidence": info["evidence"]})
    out.sort(key=lambda r: (-r["level"], r["name"]))
    return out
