from __future__ import annotations

import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .service import RedundancyService


def escape(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def status_class(status: str) -> str:
    return {
        "unique_verified": "good",
        "redundant": "warn",
        "false_positive": "warn",
        "invalid": "bad",
    }.get(status, "")


def render_page(service: RedundancyService, message: str = "") -> bytes:
    stats = service.dashboard_stats()
    records = service.list_records()
    submissions = service.recent_submissions(12)

    submission_rows = "\n".join(
        f"""
        <tr>
          <td>{escape(row['created_at'])}</td>
          <td>{escape(row['full_name'])}</td>
          <td><span class="pill {status_class(row['status'])}">{escape(row['status'])}</span></td>
          <td>{escape(row['reason'])}</td>
          <td>{escape(row['similarity_score'])}</td>
        </tr>
        """
        for row in submissions
    )

    record_rows = "\n".join(
        f"""
        <tr>
          <td>{escape(row['id'])}</td>
          <td>{escape(row['full_name'])}</td>
          <td>{escape(row['email'])}</td>
          <td>{escape(row['phone'])}</td>
          <td>{escape(row['address'])}</td>
        </tr>
        """
        for row in records
    )

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Data Redundancy Removal System</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #17202a;
      --muted: #5f6b76;
      --line: #d9e0e7;
      --surface: #ffffff;
      --band: #f4f7f9;
      --green: #177245;
      --amber: #9a6500;
      --red: #a52828;
      --blue: #2457a6;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      color: var(--ink);
      background: var(--band);
    }}
    header {{
      background: #102033;
      color: white;
      padding: 28px max(24px, calc((100vw - 1120px) / 2));
    }}
    header h1 {{ margin: 0 0 6px; font-size: 30px; letter-spacing: 0; }}
    header p {{ margin: 0; color: #d6e2ee; }}
    main {{
      width: min(1120px, calc(100vw - 32px));
      margin: 24px auto 48px;
      display: grid;
      gap: 24px;
    }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
    }}
    .metric, section {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
    }}
    .metric {{ padding: 18px; }}
    .metric strong {{ display: block; font-size: 32px; color: var(--blue); }}
    .metric span {{ color: var(--muted); }}
    section {{ padding: 20px; overflow: auto; }}
    h2 {{ margin: 0 0 16px; font-size: 20px; }}
    form {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }}
    label {{ display: grid; gap: 6px; color: var(--muted); font-size: 14px; }}
    input {{
      width: 100%;
      min-height: 42px;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 10px 12px;
      font: inherit;
      color: var(--ink);
      background: white;
    }}
    button {{
      width: fit-content;
      min-height: 42px;
      border: 0;
      border-radius: 6px;
      padding: 0 18px;
      color: white;
      background: var(--blue);
      font-weight: 700;
      cursor: pointer;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      min-width: 760px;
    }}
    th, td {{
      padding: 10px;
      border-bottom: 1px solid var(--line);
      text-align: left;
      vertical-align: top;
      font-size: 14px;
    }}
    th {{ color: var(--muted); font-weight: 700; }}
    .pill {{
      display: inline-block;
      border-radius: 999px;
      padding: 4px 8px;
      font-size: 12px;
      font-weight: 700;
      background: #edf1f5;
    }}
    .pill.good {{ color: var(--green); background: #e8f5ef; }}
    .pill.warn {{ color: var(--amber); background: #fff4db; }}
    .pill.bad {{ color: var(--red); background: #fdeaea; }}
    .message {{
      border-left: 4px solid var(--blue);
      background: white;
      padding: 12px 14px;
      border-radius: 6px;
    }}
    @media (max-width: 760px) {{
      .metrics, form {{ grid-template-columns: 1fr; }}
      header h1 {{ font-size: 24px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Data Redundancy Removal System</h1>
    <p>Validate records, remove exact duplicates, and flag near-duplicates before storage.</p>
  </header>
  <main>
    {'<div class="message">' + escape(message) + '</div>' if message else ''}
    <div class="metrics">
      <div class="metric"><strong>{stats['total_records']}</strong><span>Total records processed</span></div>
      <div class="metric"><strong>{stats['duplicates_removed']}</strong><span>Duplicates removed</span></div>
      <div class="metric"><strong>{stats['unique_records_stored']}</strong><span>Unique records stored</span></div>
    </div>

    <section>
      <h2>Add Record</h2>
      <form method="post" action="/submit">
        <label>Full name<input name="full_name" required></label>
        <label>Email<input name="email" type="email" required></label>
        <label>Phone<input name="phone" required></label>
        <label>Address<input name="address" required></label>
        <button type="submit">Submit Record</button>
      </form>
    </section>

    <section>
      <h2>Recent Processing Results</h2>
      <table>
        <thead><tr><th>Time</th><th>Name</th><th>Status</th><th>Reason</th><th>Score</th></tr></thead>
        <tbody>{submission_rows or '<tr><td colspan="5">No submissions yet.</td></tr>'}</tbody>
      </table>
    </section>

    <section>
      <h2>Stored Unique Records</h2>
      <table>
        <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Address</th></tr></thead>
        <tbody>{record_rows or '<tr><td colspan="5">No unique records stored yet.</td></tr>'}</tbody>
      </table>
    </section>
  </main>
</body>
</html>"""
    return page.encode("utf-8")


class RequestHandler(BaseHTTPRequestHandler):
    service: RedundancyService

    def do_GET(self) -> None:
        if self.path not in ("/", "/dashboard"):
            self.send_error(404, "Not found")
            return
        self._send_html(render_page(self.service))

    def do_POST(self) -> None:
        if self.path != "/submit":
            self.send_error(404, "Not found")
            return

        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        form = parse_qs(body)
        record = {
            "full_name": form.get("full_name", [""])[0],
            "email": form.get("email", [""])[0],
            "phone": form.get("phone", [""])[0],
            "address": form.get("address", [""])[0],
        }
        result = self.service.submit_record(record, source="web_form")
        message = f"{result['status']}: {result['reason']}"
        self._send_html(render_page(self.service, message))

    def log_message(self, format: str, *args: object) -> None:
        print(f"{self.address_string()} - {format % args}")

    def _send_html(self, body: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run_server(service: RedundancyService, host: str = "localhost", port: int = 8000) -> None:
    RequestHandler.service = service
    server = ThreadingHTTPServer((host, port), RequestHandler)
    print(f"Serving Data Redundancy Removal System at http://{host}:{port}")
    server.serve_forever()
