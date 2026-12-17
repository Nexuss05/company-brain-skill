# Dashboard

One self-contained HTML page (no network requests, data embedded) with:

- tiles: active projects, people, people over capacity, confirmed hours of the month, health issues;
- portfolio board: active projects in columns by phase, with health, PM, next step and a "stale" mark;
- team load: effective load per person against the 100% capacity line, with declared vs measured in the tooltip;
- hours of the selected month by project (with budget use) and by person;
- lessons waiting for approval and recently approved practices;
- the health check.

Every chart has a table view; light and dark themes follow the system, with a toggle.

```bash
python3 _system/scripts/brain.py dashboard [--month 2026-12] [--open] [--out path.html]
```

It writes `_dashboard/index.html`, which is git-ignored (it contains hours and workload: share it consciously). The central MCP server serves the same page live at `/dashboard` behind its token.

When someone asks "how are we doing?", generate it and summarise in three lines: projects at risk or stale, people over capacity or free, hours vs budget where it matters. Then point to the page.
