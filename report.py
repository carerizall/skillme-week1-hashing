"""FileWatch Week 4: integrity report and dashboard data.

Parses filewatch.log into change events, summarises counts by type
and by hour, and generates a standalone HTML or Markdown report.
Standard library only, so it runs anywhere Python does.
"""
import html
import re
import sys
from collections import Counter
from pathlib import Path

LOG_FILE = "filewatch.log"
EVENT_RE = re.compile(
    r"^(?P<time>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) INFO "
    r"(?P<type>ADDED|MODIFIED|DELETED) (?P<path>.+?)(?: \((?P<detail>.*)\))?$"
)


def parse_log(log_file=LOG_FILE):
    """Return a list of change events: dicts with time, type, path, detail."""
    path = Path(log_file)
    if not path.exists():
        return []
    events = []
    for line in path.read_text(errors="replace").splitlines():
        m = EVENT_RE.match(line.strip())
        if m:
            events.append({
                "time": m.group("time"),
                "type": m.group("type"),
                "path": m.group("path"),
                "detail": m.group("detail") or "",
            })
    return events


def counts_by_type(events):
    counts = Counter(e["type"] for e in events)
    return {t: counts.get(t, 0) for t in ("ADDED", "MODIFIED", "DELETED")}


def counts_by_hour(events):
    """Timeline data: events grouped by hour, oldest first."""
    hours = Counter(e["time"][:13] + ":00" for e in events)
    return sorted(hours.items())


def render_markdown(events):
    counts = counts_by_type(events)
    lines = [
        "# FileWatch Integrity Report",
        "",
        f"Total change events: **{len(events)}**",
        "",
        "| Type | Count |",
        "|---|---|",
    ]
    lines += [f"| {t} | {counts[t]} |" for t in counts]
    lines += ["", "## Change history", "",
              "| Time | Type | File | Detail |", "|---|---|---|---|"]
    lines += [f"| {e['time']} | {e['type']} | {e['path']} | {e['detail']} |"
              for e in events] or ["| - | - | No changes recorded | - |"]
    lines += ["", "## Timeline (events per hour)", ""]
    lines += [f"- {hour}: {n}" for hour, n in counts_by_hour(events)] or ["- No events"]
    return "\n".join(lines) + "\n"


def render_html(events):
    counts = counts_by_type(events)
    rows = "\n".join(
        f"<tr><td>{html.escape(e['time'])}</td><td>{e['type']}</td>"
        f"<td>{html.escape(e['path'])}</td><td>{html.escape(e['detail'])}</td></tr>"
        for e in events
    ) or '<tr><td colspan="4">No changes recorded</td></tr>'
    timeline = "\n".join(
        f"<li>{html.escape(hour)}: {n} event(s)</li>"
        for hour, n in counts_by_hour(events)
    ) or "<li>No events</li>"
    cards = "\n".join(
        f'<div class="card"><h2>{counts[t]}</h2><p>{t}</p></div>' for t in counts
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>FileWatch Integrity Report</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem;background:#0d1117;color:#e6edf3}}
.cards{{display:flex;gap:1rem}} .card{{background:#161b22;padding:1rem 2rem;border-radius:8px;text-align:center}}
table{{border-collapse:collapse;width:100%;margin-top:1rem}}
th,td{{border:1px solid #30363d;padding:.5rem;text-align:left}}
</style></head><body>
<h1>FileWatch Integrity Report</h1>
<p>Total change events: <strong>{len(events)}</strong></p>
<div class="cards">{cards}</div>
<h2>Change history</h2>
<table><tr><th>Time</th><th>Type</th><th>File</th><th>Detail</th></tr>
{rows}</table>
<h2>Timeline (events per hour)</h2>
<ul>{timeline}</ul>
</body></html>
"""


def generate_report(log_file=LOG_FILE, output="report.html"):
    events = parse_log(log_file)
    text = render_markdown(events) if output.endswith(".md") else render_html(events)
    Path(output).write_text(text)
    return output, len(events)


if __name__ == "__main__":
    log = sys.argv[1] if len(sys.argv) > 1 else LOG_FILE
    out = sys.argv[2] if len(sys.argv) > 2 else "report.html"
    name, total = generate_report(log, out)
    print(f"Report written to {name} ({total} change events)")
