"""Loopback-only, single-session onboarding with server-rendered forms."""
from contextlib import closing
from html import escape
from datetime import date
import shlex
import unskip_activities as activities
from unskip_schedule import planning_year, describe, normalize
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import secrets
from urllib.parse import parse_qs
import webbrowser

from unskip_rules import activate, assess, save_goals


STYLE = """
* {box-sizing:border-box}
body {margin:0;background:#f6f9f7;color:#173c35;font:16px/1.5 -apple-system,BlinkMacSystemFont,Arial,sans-serif}
main {display:grid;grid-template-columns:36% 64%;min-height:100vh}
aside {background:#124e46;color:white;position:relative;overflow:hidden;padding:54px 12%;display:flex;flex-direction:column}
.logo {font-weight:750;font-size:30px;letter-spacing:-1.3px}
.logo b {color:#f8ce78;margin-right:9px}
ol {list-style:none;margin:70px 0 0;padding:0;position:relative;z-index:1}
li {display:flex;align-items:center;gap:14px;padding:12px 0;color:#b3d4ca}
li span {border:1px solid #79aaa0;border-radius:50%;width:32px;line-height:30px;text-align:center;font-size:14px}
li[aria-current] {font-weight:700;color:white}
li[aria-current] span {background:#f8ce78;color:#173c35;border-color:transparent}
.land {position:absolute;bottom:0;left:0;width:100%;height:min(39vh,350px);overflow:hidden}
.land:before {content:'';position:absolute;top:8%;left:49%;width:30%;aspect-ratio:1;border-radius:50%;background:#f8ce78}
.land i {position:absolute;border-radius:50%;width:170%;height:145%;background:#5ea693;transform:rotate(-14deg);top:34%;left:-9%}
.land i+i {background:#2c786c;left:-65%;top:49%;transform:rotate(15deg)}
.land i:last-child {background:#103f3b;top:69%;left:1%;transform:rotate(-16deg)}
section {width:min(570px,84%);margin:auto;padding:52px 0}
small {font:600 12px Menlo,monospace;text-transform:uppercase;letter-spacing:1.6px;color:#47776a}
h1 {font:normal clamp(38px,4vw,58px)/1.07 Georgia,serif;letter-spacing:-1.8px;margin:20px 0}
p {color:#48635d;margin:14px 0 24px}
label {display:block;font-weight:600;font-size:15px;margin:18px 0}
textarea,input,select {display:block;width:100%;font:inherit;font-weight:400;color:inherit;padding:12px 14px;background:white;border:1px solid #adc4bb;border-radius:9px;margin-top:7px}
textarea {font-size:17px;line-height:2.1;resize:vertical;min-height:185px;background:repeating-linear-gradient(white 0 34.7px,#e5efeb 34.7px 35.7px) 0 12px}
:focus-visible {outline:3px solid #428775;outline-offset:3px}
button {font:inherit;font-weight:600;color:white;background:#125d50;border:0;border-radius:30px;padding:13px 24px;cursor:pointer}
button:hover {background:#093c34}
.secondary {background:transparent;color:#125d50;padding-left:0}
.secondary:hover {background:transparent;text-decoration:underline}
footer {display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:26px;flex-wrap:wrap}
footer span {font-size:14px;color:#48635d}
article,.notice {background:#e1efe9;padding:18px 22px;border-radius:12px;margin:15px 0;overflow-wrap:anywhere}
.notice {background:#fff0ce;color:#684415}
article p {margin:6px 0}
code {font:14px/1.6 Menlo,monospace;overflow-wrap:anywhere}
@media(max-height:650px){.land{height:23vh}ol{margin-top:25px}}
@media(max-width:760px){
main{display:block}aside{padding:18px 6%}.logo{font-size:23px}ol{display:flex;justify-content:space-between;margin:12px 0 0}
li{font-size:13px;gap:5px;padding:0}li span{width:22px;line-height:20px;font-size:12px}
.land{display:none}section{width:88%;padding:32px 0}footer{align-items:flex-start;flex-direction:column}
}
"""


def page(step, body):
    steps = ["Your list", "Your plan", "Review"]
    items = []
    for index, name in enumerate(steps, 1):
        active = ' aria-current="step"' if step == index else ''
        marker = "✓" if step > index else str(index)
        items.append(f'<li{active}><span>{marker}</span>{name}</li>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Unskip · Resolution setup</title><style>{STYLE}</style></head>
    <body><main><aside><div class="logo"><b>↗</b>Unskip</div><ol>{''.join(items)}</ol>
    <div class="land" aria-hidden="true"><i></i><i></i><i></i></div></aside>
    <section>{body}</section></main></body></html>"""


def render(db, fields):
    stage = fields.get("stage", "start")
    if stage == "start":
        count = db.execute("SELECT COUNT(*) FROM resolutions WHERE plan IS NULL").fetchone()[0]
        saved = f"{count} saved for later" if count else "Saved on this device"
        return page(1, f"""<small>✨ Unskip · {planning_year(date.today())}</small><h1>What would you like to do in {planning_year(date.today())}?</h1>
        <p>Type, paste or dictate your list. Rough ideas are welcome.</p>
        <form method="post"><label>One resolution per line
        <textarea autofocus name="goals" rows="5" placeholder="Read 12 books this year&#10;Walk after dinner&#10;Call my parents more often"
        {'' if count else 'required'}>{escape(fields.get('goals',''))}</textarea></label>
        <footer><span>{saved}</span><button name="stage" value="list">Choose a goal →</button></footer></form>""")
    excluded = 0
    if stage == "list":
        excluded = save_goals(db, fields.get("goals", "").splitlines())
    if stage not in ("list", "edit", "review", "activate"):
        raise ValueError("Unknown setup step.")
    pending = dict(db.execute("SELECT id,goal FROM resolutions WHERE plan IS NULL ORDER BY id"))
    notice = ('<div class="notice" role="alert">Some entries could involve harm. '
              'They were left out. Describe the safe outcome you want.</div>' if excluded else '')
    if not pending:
        return page(1, notice + '<h1>Add a resolution first</h1><a href="/">Back to your list</a>')
    key = int(next(iter(pending)) if stage == "list" else fields.get("key", ""))
    if key not in pending:
        raise ValueError("This plan is already active or unavailable.")
    names = ["reason", "action", "fallback", "start", "begins", "weekdays", "annual"]
    values = [fields.get(name, "").strip() for name in names]
    if stage == "list" and date.today().month in (1, 12) and not values[4]:
        values[4] = f"{planning_year(date.today())}-01-01"
    values[2] = values[2] or "Resume when it fits."
    values[5] = values[5] or "daily"
    reason, action, fallback, start, begins, weekdays, annual = map(escape, values)
    spec = fields.get("activities", "").strip()
    error = ""
    if stage in ("review", "activate"):
        try:
            targets, values[4], values[6] = activities.prepare(spec, values[4], values[6])
            goal, warnings = assess(db, key, *values)
        except ValueError as exc:
            error = f'<div class="notice" role="alert">{escape(str(exc))}</div>'
    if stage in ("list", "edit") or error:
        options = "".join(f'<option value="{i}" {"selected" if i == key else ""}>{escape(title)}</option>'
                          for i, title in pending.items())
        return page(2, f"""<small>One commitment</small><h1>Make it fit your life.</h1>
        {notice}{error}<form method="post"><label>Which goal comes first?<select name="key">{options}</select></label>
        <label>Why does it matter? (optional)<input name="reason" value="{reason}" maxlength="500"></label>
        <label>Action<input required name="action" value="{action}" placeholder="Read 10 pages" maxlength="500"></label>
        <label>Smaller step (optional)<input name="fallback" value="{fallback}" placeholder="Read one page" maxlength="500"></label>
        <label>Reminder time (leave blank to track quietly)<input type="time" name="start" value="{start}"></label>
        <label>Start tracking (blank for January 1 of the planning year with an annual target, otherwise today)<input type="date" name="begins" value="{begins}"></label>
        <details><summary>Choose days or set an annual target</summary>
        <label>Reminder days (daily or mon,wed,fri)<input name="weekdays" value="{weekdays}"></label>
        <label>Completed days per year<input type="number" min="1" max="366" name="annual" value="{annual}"></label>
        <label>Or count activities separately per year<input name="activities" value="{escape(spec)}"
            placeholder="Gym=52, Yoga=52"></label>
        </details>
        <footer><a href="/">Add more goals</a><button name="stage" value="review">Review plan →</button></footer></form>""")
    timing = normalize(*values[3:])
    schedule = escape(describe(start, *timing))
    if targets:
        schedule += " · " + escape(activities.label(targets))
    if stage == "activate":
        plan = activate(db, key, *values, targets=targets)
        example = " " + escape(shlex.quote(next(iter(targets)))) if targets else ""
        heading = "Your plan is upcoming." if timing[0] > date.today().isoformat() else "Your plan is active."
        return page(4, f"""<small>Plan #{plan} · Saved locally</small><h1>{heading}</h1>
        <article>{schedule}</article>
        {'<p>Reminders appear at an eligible coding break or in the standalone viewer.</p>' if start else '<p>Saved without reminders. Log progress from the start date.</p>'}
        <p>Log a completion with <code>python unskip.py done {plan}{example}</code>.</p>
        <p>You can close this tab and stop the setup server with Ctrl+C.</p>
        <a href="/">Choose another resolution</a>""")
    hidden = "".join(f'<input type="hidden" name="{name}" value="{escape(value)}">'
                     for name, value in zip(names, values))
    hidden += f'<input type="hidden" name="activities" value="{escape(spec)}">'
    notes = "".join(f'<div class="notice">{escape(text)}</div>' for text in warnings)
    why = f"<p>{reason}</p>" if reason else ""
    return page(3, f"""<small>Confirm your commitment</small><h1>Does this fit your day?</h1>
    <article><strong>{escape(goal)}</strong>{why}</article>
    <article><small>{schedule}</small>
    <p><code>{action} · Smaller option: {fallback}</code></p></article>{notes}
    <p>Check that the plan is safe for you and others. Pick up again when it fits.</p>
    <form method="post">{hidden}<input type="hidden" name="key" value="{key}">
    <footer><button class="secondary" name="stage" value="edit">← Edit plan</button>
    <button name="stage" value="activate">Save plan</button></footer></form>""")


def serve(connect_db, open_browser=True):
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *args):
            pass

        def do_GET(self):
            self.respond(False)

        def do_POST(self):
            self.respond(True)

        def respond(self, post):
            if self.headers.get("Host") != host or self.path != "/":
                return self.send_error(404)
            fields = {}
            try:
                if post:
                    if self.headers.get("Origin") != url or self.headers.get_content_type() != "application/x-www-form-urlencoded":
                        return self.send_error(403)
                    size = int(self.headers.get("Content-Length", 0))
                    if not 0 < size <= 65536:
                        return self.send_error(413)
                    data = parse_qs(self.rfile.read(size).decode(), max_num_fields=16)
                    fields = {name: values[0] for name, values in data.items()}
                    if fields.get("token") != token:
                        return self.send_error(403)
                with closing(connect_db()) as db:
                    html = render(db, fields)
            except (ValueError, OverflowError):
                html = page(1, '<h1>Check your list</h1><p>Use up to 500 characters per line and choose a pending goal.</p><a href="/">Return to setup</a>')
            form = '<form method="post">'
            body = html.replace(form, form + f'<input type="hidden" name="token" value="{token}">').encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        host = f"127.0.0.1:{server.server_port}"
        url = f"http://{host}"
        print(f"Unskip setup: {url}  ·  Ctrl+C to stop", flush=True)
        if open_browser:
            webbrowser.open(url)
        server.serve_forever()
