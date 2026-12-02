"""qa-toolkit: a small practice website for VISUAL CHECKS - switch on look-changes and watch them get caught.

Use it to learn and demo visual regression safely, on your own computer only:
    python3 visual_demo_app.py                          # runs on http://localhost:8810
    python3 visual_demo_app.py --change button-moved    # start with a change already switched on

Pages to check:   /  (Home)    /courses  (Courses)    /profile  (Profile)
Control page:     /_demo  - switch each change on / off with one click (no restart needed)

Parts that change on EVERY visit (to practise masking): the clock (.clock) and the tip of the day (.tip).
    python3 <toolkit>/scripts/visual_check.py --mask ".clock" --mask ".tip" \\
        "Home=http://localhost:8810/" "Courses=http://localhost:8810/courses" "Profile=http://localhost:8810/profile"

Changes you can switch on (what a real release might break):
    button-moved     Home: the Resume button is pushed down
    button-colour    Home: the Resume button turns red
    price            Courses: "15.00" becomes "1500" (one full stop missing - a tiny but serious change)
    logo-missing     every page: the logo is gone
    overlap          Courses: a long course title runs over the card next to it
    banner           Home: a new banner at the top pushes everything down
    phone-overflow   Courses: on a phone the table is too wide and the page scrolls sideways (desktop unchanged)
    text-size        Profile: labels are one pixel bigger
Stop it with Ctrl+C.
"""
import argparse
import datetime
import random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

CHANGES = {
    "button-moved": "Home: the Resume button is pushed down",
    "button-colour": "Home: the Resume button turns red",
    "price": 'Courses: "15.00" becomes "1500"',
    "logo-missing": "Every page: the logo is gone",
    "overlap": "Courses: a long course title runs over the next card",
    "banner": "Home: a new banner pushes everything down",
    "phone-overflow": "Courses: on a phone the table scrolls sideways",
    "text-size": "Profile: labels are one pixel bigger",
}
ACTIVE = set()

TIPS = ["Short daily lessons beat long weekly ones.", "Take notes in your own words.",
        "Teach what you learned to a colleague.", "Review yesterday's lesson before starting a new one."]

LOGO = """<svg class="logo" width="132" height="32" viewBox="0 0 132 32" aria-label="LearnBox logo">
<rect width="32" height="32" rx="8" fill="#2b6cb0"/><path d="M9 9v14h13" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round"/>
<text x="40" y="22" font-family="Arial" font-size="17" font-weight="700" fill="#1a202c">LearnBox</text></svg>"""


def page(title, body, active_nav):
    on = lambda c: c in ACTIVE
    extra_css = []
    if on("logo-missing"):
        extra_css.append(".logo{visibility:hidden}")
    if on("text-size"):
        extra_css.append(".field label{font-size:15px}")
    nav = "".join('<a href="%s" class="%s">%s</a>' % (href, "on" if name == active_nav else "", name)
                  for name, href in [("Home", "/"), ("Courses", "/courses"), ("Profile", "/profile")])
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>%s - LearnBox</title>
<style>
 * { box-sizing:border-box } body { margin:0; font-family:Arial, sans-serif; color:#1a202c; background:#f7fafc }
 header { display:flex; align-items:center; gap:24px; padding:14px 24px; background:#fff; border-bottom:1px solid #e2e8f0; flex-wrap:wrap }
 nav a { margin-right:16px; color:#4a5568; text-decoration:none; font-size:15px } nav a.on { color:#2b6cb0; font-weight:700 }
 .clock { margin-left:auto; color:#718096; font-size:13px; display:inline-block; width:110px; text-align:right }  /* fixed width: the mask box never changes size */
 main { max-width:960px; margin:0 auto; padding:24px }
 .hero { background:#2b6cb0; color:#fff; padding:28px; border-radius:10px }
 .hero h1 { margin:0 0 6px; font-size:26px } .hero p { margin:0 }
 .card { background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:18px; margin-top:18px }
 .btn { display:inline-block; margin-top:14px; padding:11px 22px; background:#38a169; color:#fff; border:0; border-radius:6px; font-size:15px }
 .tip { margin-top:18px; padding:12px 16px; background:#fefcbf; border-radius:8px; font-size:14px; height:64px; overflow:hidden }  /* fixed height: a changing tip never moves the page */
 .grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(200px, 1fr)); gap:16px; margin-top:18px }
 .course { background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:16px; min-height:120px }
 .course h3 { margin:0 0 8px; font-size:16px } .price { font-weight:700; color:#2f855a }
 .tablewrap { margin-top:22px; background:#fff; border:1px solid #e2e8f0; border-radius:10px; overflow:hidden }
 table { width:100%%; border-collapse:collapse; font-size:14px } th, td { text-align:left; padding:10px 12px; border-bottom:1px solid #edf2f7 }
 .banner { background:#fed7d7; color:#822727; padding:16px 24px; font-size:15px; height:90px }
 .field { margin-bottom:14px } .field label { display:block; font-size:14px; color:#4a5568; margin-bottom:4px }
 .field input { width:100%%; max-width:420px; padding:9px 10px; border:1px solid #cbd5e0; border-radius:6px; font-size:15px }
 %s
</style></head><body>%s
<header>%s<nav>%s</nav><span class="clock">Now: %s</span></header>
<main>%s</main>
<script>setInterval(function(){var c=document.querySelector('.clock'); if(c) c.textContent='Now: '+new Date().toTimeString().slice(0,8);},1000)</script>
</body></html>""" % (title, " ".join(extra_css),
                     '<div class="banner">New: certificates can now be shared on LinkedIn. Try it from your profile.</div>' if (on("banner") and active_nav == "Home") else "",
                     LOGO, nav, datetime.datetime.now().strftime("%H:%M:%S"), body)


def home():
    style = []
    if "button-moved" in ACTIVE:
        style.append("margin-top:60px")
    if "button-colour" in ACTIVE:
        style.append("background:#e53e3e")
    btn = '<button class="btn" style="%s">Resume course</button>' % ";".join(style)
    return page("Home", """
<div class="hero"><h1>Welcome back, learner</h1><p>You are 2 lessons away from your next certificate.</p></div>
<div class="card"><b>Continue learning</b><br>Fire safety basics - lesson 4 of 6<br>%s</div>
<div class="tip">Tip of the day: %s</div>""" % (btn, random.choice(TIPS)), "Home")


def courses():
    price = "1500" if "price" in ACTIVE else "15.00"
    long_title = ("Information security for everyone working remotely" if "overlap" in ACTIVE else "Information security")
    overlap_css = ' style="white-space:nowrap; position:relative; z-index:1"' if "overlap" in ACTIVE else ""
    table_css = ' style="min-width:760px"' if "phone-overflow" in ACTIVE else ""
    wrap_css = ' style="overflow:visible"' if "phone-overflow" in ACTIVE else ""
    cards = [("Fire safety basics", "6 lessons", "Free"), (long_title, "8 lessons", "$" + price),
             ("Code of conduct", "4 lessons", "Free"), ("First aid at work", "5 lessons", "$9.00")]
    grid = "".join('<div class="course"><h3%s>%s</h3>%s<br><span class="price">%s</span></div>' % (
        overlap_css if t == long_title else "", t, n, p) for t, n, p in cards)
    rows = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % r for r in [
        ("Fire safety basics", "Completed", "12 Nov 2026", "100%"), ("Code of conduct", "In progress", "-", "50%"),
        ("Information security", "Not started", "-", "0%")])
    return page("Courses", """<h1 style="margin:0">Courses</h1>
<div class="grid">%s</div>
<div class="tablewrap"%s><table%s><thead><tr><th>Course</th><th>Status</th><th>Completed on</th><th>Progress</th></tr></thead><tbody>%s</tbody></table></div>""" % (
        grid, wrap_css, table_css, rows), "Courses")


def profile():
    fields = [("Full name", "Asha Learner"), ("Email", "asha@example.com"), ("Department", "Operations"), ("Manager", "R. Mehta")]
    body = "".join('<div class="field"><label>%s</label><input value="%s" readonly></div>' % f for f in fields)
    return page("Profile", '<h1 style="margin:0 0 16px">My profile</h1><div class="card">%s</div>' % body, "Profile")


def control():
    rows = "".join('<tr><td><code>%s</code></td><td>%s</td><td><b style="color:%s">%s</b></td><td><a href="/_demo?toggle=%s">%s</a></td></tr>' % (
        k, v, "#c53030" if k in ACTIVE else "#2f855a", "ON" if k in ACTIVE else "off", k, "switch off" if k in ACTIVE else "switch on")
        for k, v in CHANGES.items())
    return """<!doctype html><html><head><meta charset="utf-8"><title>Visual demo - control</title>
<style>body{font-family:Arial;margin:30px;max-width:900px} td,th{padding:8px 12px;border-bottom:1px solid #ddd;text-align:left} code{background:#eee;padding:1px 5px}</style></head>
<body><h1>Visual demo - control page</h1>
<p>Switch a change on, run the visual check, and see if it is caught. <a href="/_demo?reset=1">Switch everything off</a></p>
<table><tr><th>Change</th><th>What it does</th><th>Now</th><th></th></tr>%s</table>
<p>Pages: <a href="/">Home</a> · <a href="/courses">Courses</a> · <a href="/profile">Profile</a></p></body></html>""" % rows


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/_demo":
            if "toggle" in q and q["toggle"][0] in CHANGES:
                ACTIVE.symmetric_difference_update({q["toggle"][0]})
                print("Changes switched on: %s" % (", ".join(sorted(ACTIVE)) or "none"), flush=True)
            if "reset" in q:
                ACTIVE.clear()
                print("All changes switched off", flush=True)
            if q:
                self.send_response(303)
                self.send_header("Location", "/_demo")
                self.end_headers()
                return
            body = control()
        elif u.path == "/":
            body = home()
        elif u.path == "/courses":
            body = courses()
        elif u.path == "/profile":
            body = profile()
        else:
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<h1>Page not found</h1>")
            return
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def main():
    parser = argparse.ArgumentParser(description="Practice website for visual checks - switch on look-changes")
    parser.add_argument("--port", type=int, default=8810)
    parser.add_argument("--change", action="append", default=[], choices=sorted(CHANGES), help="start with this change switched on (repeat for more)")
    args = parser.parse_args()
    ACTIVE.update(args.change)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)   # your computer only
    print("Visual demo running on http://localhost:%d  (Ctrl+C to stop)" % args.port)
    print("Control page: http://localhost:%d/_demo   Changes on: %s" % (args.port, ", ".join(sorted(ACTIVE)) or "none"))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
