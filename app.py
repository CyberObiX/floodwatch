"""Web UI for FloodWatch (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8026
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
community, river, rainfall and river-level data is fictional DEMO
data — this tool does not use any live weather or river-gauge data
and cannot predict a real flood. It must never be relied on for
real flood safety decisions.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import DEMO_COMMUNITIES, alert_log, predict, rank_communities

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>FloodWatch — flood risk by community</title>
<style>
body {{ font-family: sans-serif; max-width: 760px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
select, input[type=text] {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
.score {{ font-size: 1.4em; font-weight: bold; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #999; padding: 0.4em 0.6em; text-align: left; }}
th {{ background: #eee; }}
.evacuate {{ color: #b00000; font-weight: bold; }}
.warning {{ color: #b26a00; font-weight: bold; }}
</style></head>
<body>
<h1>FloodWatch</h1>
<p>Early flood warnings by community, from rainfall and river-level
data — so a riverine community hears the warning before the water
reaches its homes, not after. Pick a community to see its risk
score, what drives it, and what to do now — or see every community
ranked, and the alert log.</p>
<p class="demo"><b>DEMO DATA:</b> every community, river, rainfall
figure and river level below is fictional, invented for
demonstration only. This tool does <b>not</b> use any live weather
or river-gauge data and <b>cannot</b> predict a real flood. It must
<b>never</b> be relied on for real flood safety decisions. For real
flood safety, follow the official warnings issued by the
responsible authorities in your area.</p>
<form method="post" action="/">
  <label>Community
    <select name="community">
      <option value="all">All communities — ranked</option>
      {options}
    </select></label>
  <label>Or type a community name or code
    <input type="text" name="community_text" value="{community_text}"
           placeholder="e.g. Ada Riverside or FLD-01"></label>
  <button type="submit">Check flood risk</button>
</form>
<p><a href="/?community=all">All communities — ranked</a> &middot;
<a href="/alerts">Alert log</a></p>
{result}
</body></html>
"""

RESULT_HTML = """<hr>
<p class="score">{name} ({code}) — DEMO data<br>
Flood risk: {score}/100 — {level}</p>
<p>River: {river} &middot; Rainfall in the last 7 days: {rainfall:.0f} mm
&middot; River level: {level_m:.1f} m &middot; Danger level:
{danger:.1f} m &middot; Margin to danger: {margin:.1f} m &middot;
River trend: {trend}</p>
<ul>{findings}</ul>
<h2>What to do now</h2>
<ul>{advice}</ul>
"""

RANKED_HTML = """<hr>
<h2>Flood risk by community — ranked highest risk first (DEMO data)</h2>
<table>
<tr><th>#</th><th>Community</th><th>River</th><th>Rain (7d)</th>
<th>River level</th><th>Danger level</th><th>Trend</th><th>Score</th>
<th>Level</th></tr>
{rows}
</table>
<p>Click a community below to see its full breakdown.</p>
<ul>{links}</ul>
"""

ALERTS_HTML = """<hr>
<h2>Alert log — communities at WARNING or EVACUATE (DEMO data)</h2>
<ul>{alerts}</ul>
<p>These are DEMO alerts from fictional data, not real warnings.</p>
"""

UNKNOWN_HTML = """<hr>
<p><b>Unknown community:</b> {value}</p>
<p>Pick a community from the list above, or choose
"All communities — ranked".</p>
"""


def _community_options(selected: str) -> str:
    rows = []
    for community in DEMO_COMMUNITIES:
        sel = " selected" if community.name == selected else ""
        rows.append(
            f'<option value="{html.escape(community.name)}"{sel}>'
            f"{html.escape(community.name)} ({html.escape(community.code)})"
            "</option>"
        )
    return "\n".join(rows)


def _render_report(report) -> str:
    community = report.community
    margin = community.danger_level_m - community.river_level_m
    findings = "".join(
        f"<li><b>[{f.points} pts] {html.escape(f.factor)}</b> — "
        f"{html.escape(f.detail)}</li>"
        for f in report.findings
    )
    advice = "".join(f"<li>{html.escape(a)}</li>" for a in report.advice)
    return RESULT_HTML.format(
        name=html.escape(community.name),
        code=html.escape(community.code),
        score=report.score,
        level=html.escape(report.level),
        river=html.escape(community.river),
        rainfall=community.rainfall_7d_mm,
        level_m=community.river_level_m,
        danger=community.danger_level_m,
        margin=margin,
        trend=html.escape(community.trend),
        findings=findings,
        advice=advice,
    )


def _render_ranked() -> str:
    reports = rank_communities()
    rows = "".join(
        f"<tr><td>{i}</td><td>{html.escape(r.community.name)}</td>"
        f"<td>{html.escape(r.community.river)}</td>"
        f"<td>{r.community.rainfall_7d_mm:.0f} mm</td>"
        f"<td>{r.community.river_level_m:.1f} m</td>"
        f"<td>{r.community.danger_level_m:.1f} m</td>"
        f"<td>{html.escape(r.community.trend)}</td>"
        f"<td>{r.score}/100</td>"
        f"<td>{html.escape(r.level)}</td></tr>"
        for i, r in enumerate(reports, start=1)
    )
    links = "".join(
        f'<li><a href="/?community={urllib.parse.quote(r.community.name)}">'
        f"{html.escape(r.community.name)} — {r.score}/100 "
        f"{html.escape(r.level)}</a></li>"
        for r in reports
    )
    return RANKED_HTML.format(rows=rows, links=links)


def _render_alerts() -> str:
    alerts = alert_log()
    if not alerts:
        items = ("<li>No community is at WARNING or EVACUATE in the "
                 "DEMO data.</li>")
    else:
        items = "".join(
            f'<li><b>[{html.escape(a.level)}] '
            f'{html.escape(a.community)} ({html.escape(a.code)}) — '
            f'{a.score}/100</b><br>{html.escape(a.message)}</li>'
            for a in alerts
        )
    return ALERTS_HTML.format(alerts=items)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, community="", community_text="", result="") -> str:
        return FORM_HTML.format(
            options=_community_options(community),
            community_text=html.escape(community_text),
            result=result,
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/alerts":
            self._send(self._page(result=_render_alerts()))
            return
        query = urllib.parse.parse_qs(parsed.query)
        community = query.get("community", [""])[0].strip()
        if not community:
            self._send(self._page())
            return
        if community.lower() == "all":
            self._send(self._page(result=_render_ranked()))
            return
        report = predict(community)
        if report is None:
            self._send(self._page(
                result=UNKNOWN_HTML.format(value=html.escape(community))))
            return
        self._send(self._page(community=report.community.name,
                              result=_render_report(report)))

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        typed = get("community_text")
        chosen = typed or get("community")
        if not chosen or chosen.lower() == "all":
            self._send(self._page(community_text=typed,
                                  result=_render_ranked()))
            return
        report = predict(chosen)
        if report is None:
            self._send(self._page(
                community_text=typed,
                result=UNKNOWN_HTML.format(value=html.escape(chosen))))
            return
        self._send(self._page(community=report.community.name,
                              community_text=typed,
                              result=_render_report(report)))


def main() -> None:
    parser = argparse.ArgumentParser(description="FloodWatch web UI")
    parser.add_argument("--port", type=int, default=8026)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
