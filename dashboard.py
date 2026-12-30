"""FileWatch Week 4 dashboard.

A small local web page showing recent changes, counts by type and an
hourly timeline, read live from filewatch.log. Standard library only.

Run:  python dashboard.py
Then open http://127.0.0.1:5000 in your browser. Ctrl+C stops it.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer

from report import LOG_FILE, counts_by_hour, counts_by_type, parse_log
import html

HOST, PORT = "127.0.0.1", 5000


def render_dashboard(events):
    counts = counts_by_type(events)
    recent = list(reversed(events[-20:]))
    rows = "\n".join(
        f"<tr><td>{html.escape(e['time'])}</td><td>{e['type']}</td>"
        f"<td>{html.escape(e['path'])}</td><td>{html.escape(e['detail'])}</td></tr>"
        for e in recent
    ) or '<tr><td colspan="4">No changes recorded yet</td></tr>'
    timeline = counts_by_hour(events)
    peak = max((n for _, n in timeline), default=1)
    bars = "\n".join(
        f'<div class="bar-row"><span>{html.escape(hour)}</span>'
        f'<div class="bar" style="width:{max(4, n * 100 // peak)}%"></div>'
        f"<span>{n}</span></div>"
        for hour, n in timeline
    ) or "<p>No events yet</p>"
    cards = "\n".join(
        f'<div class="card"><h2>{counts[t]}</h2><p>{t}</p></div>' for t in counts
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="10">
<title>FileWatch Dashboard</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem;background:#0d1117;color:#e6edf3}}
.cards{{display:flex;gap:1rem}} .card{{background:#161b22;padding:1rem 2rem;border-radius:8px;text-align:center}}
table{{border-collapse:collapse;width:100%;margin-top:1rem}}
th,td{{border:1px solid #30363d;padding:.5rem;text-align:left}}
.bar-row{{display:flex;align-items:center;gap:.5rem;margin:.25rem 0}}
.bar{{background:#2ea043;height:1rem;border-radius:4px;min-width:4px}}
</style></head><body>
<h1>FileWatch Dashboard</h1>
<p>Total change events: <strong>{len(events)}</strong> (refreshes every 10 seconds)</p>
<div class="cards">{cards}</div>
<h2>Timeline (events per hour)</h2>
{bars}
<h2>Latest changes</h2>
<table><tr><th>Time</th><th>Type</th><th>File</th><th>Detail</th></tr>
{rows}</table>
</body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = render_dashboard(parse_log(LOG_FILE)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), Handler)
    print(f"FileWatch dashboard at http://{HOST}:{PORT} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped cleanly.")
