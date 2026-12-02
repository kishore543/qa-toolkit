"""Visual regression report in plain words, from what visual_check.py saved.

    python3 <toolkit>/scripts/visual_report.py [--out reports/visual]

Reads <out>/visual-results.json, writes <out>/visual-report.html (one file, pictures inside,
so it can be sent to anyone). Changed pages come first, each with:
  before (baseline) | now | difference in red, a slider to wipe between before and now,
  where on the page the change is, and what to do next (approve it, or report it as a bug).
"""
import argparse
import base64
import datetime
import html
import io
import json
import os
import sys

STATUS = [  # status, css, icon, meaning
    ("Changed", "warn", "🟠", "looks different from the baseline - a person must review"),
    ("Size changed", "serious", "📐", "the page got taller, shorter or wider - review"),
    ("Could not open", "crit", "⛔", "page did not load - nothing was compared"),
    ("Approved", "good", "👍", "a person accepted the change - it is now the baseline"),
    ("New", "none", "🆕", "no baseline yet - this run saved one"),
    ("Same", "good", "✅", "looks the same as the baseline"),
]
CSS_OF = {s[0]: s[1] for s in STATUS}
ICON_OF = {s[0]: s[2] for s in STATUS}
ORDER = {s[0]: i for i, s in enumerate(STATUS)}


def esc(t):
    return html.escape(str(t if t is not None else ""))


def picture(path, max_w, quality=82):
    """Embed a screenshot (scaled down to max_w wide) as JPEG data; '' if missing."""
    if not path or not os.path.isfile(path):
        return ""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, max(1, im.height * max_w // im.width)), Image.LANCZOS)
    if im.height > 6000:  # very long pages: keep the top part, the report says so
        im = im.crop((0, 0, im.width, 6000))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def where_text(r):
    box = r.get("change_box")
    if not box:
        return ""
    x1, y1, x2, y2 = box
    w, h = (r.get("current_size") or [0, 0])
    part = []
    if h:
        mid = (y1 + y2) / 2.0 / h
        part.append("top" if mid < 0.34 else "middle" if mid < 0.67 else "bottom")
    if w:
        midx = (x1 + x2) / 2.0 / w
        part.append("left" if midx < 0.34 else "centre" if midx < 0.67 else "right")
    return "%s of the page - the changes sit inside the box from %d,%d to %d,%d px (left,top to right,bottom)" % (
        " ".join(part).replace("middle centre", "centre").capitalize(), x1, y1, x2, y2)


def verdict(data):
    c = data.get("counts", {})
    changed = c.get("Changed", 0) + c.get("Size changed", 0)
    failed = c.get("Could not open", 0)
    new = c.get("New", 0)
    total = len(data.get("results", []))
    if changed:
        return ("warnv", "CHANGES TO REVIEW",
                "%d of %d screenshot%s look%s different from the baseline. Look at each one: approve it if the change was "
                "meant, or report it as a bug if not." % (changed, total, "" if total == 1 else "s", "s" if changed == 1 else ""))
    if failed:
        return ("blocked", "COULD NOT CHECK EVERYTHING",
                "%d page%s did not open, so %s not compared. Nothing else changed." % (failed, "" if failed == 1 else "s", "it was" if failed == 1 else "they were"))
    if new == total:
        return ("blocked", "BASELINE SAVED",
                "This was the first run, so there was nothing to compare with. %d baseline screenshot%s saved - "
                "run again after the next change to compare." % (new, " was" if new == 1 else "s were"))
    extra = " %d new baseline%s saved." % (new, " was" if new == 1 else "s were") if new else ""
    approved = c.get("Approved", 0)
    if approved:
        extra += " %d change%s approved by a person and %s now the baseline." % (approved, "" if approved == 1 else "s", "is" if approved == 1 else "are")
    if approved and approved == total:
        return ("pass", "ALL CHANGES APPROVED", "Every screenshot changed, and a person reviewed and approved each one - they are the new baselines.")
    return ("pass", "NO CHANGES" if not approved else "ALL CHANGES APPROVED", "Every other page looks the same as its baseline.%s" % extra
            if approved else "Every compared page looks the same as its baseline.%s" % extra)


def approve_cmd(data, r):
    parts = ["python3 &lt;toolkit&gt;/scripts/visual_check.py --approve %s" % esc(r["key"])]
    if data.get("browser", "").split()[0] not in ("", "chromium"):
        parts.append("--browser " + esc(data["browser"].split()[0]))
    return " ".join(parts)


def change_card(data, r):
    css = CSS_OF.get(r["status"], "none")
    base = picture(r.get("baseline"), 1000)
    cur = picture(r.get("current"), 1000)
    diff = picture(r.get("diff"), 1000)
    where = where_text(r)
    size_line = ""
    if r.get("size_changed"):
        size_line = "<dt>Size</dt><dd>was %d × %d px, now %d × %d px</dd>" % tuple(r["baseline_size"] + r["current_size"])
    warn = '<p class="checknote">⚠️ %s</p>' % esc(r["mask_warning"]) if r.get("mask_warning") else ""
    slider = ""
    if base and cur:
        slider = """<details class="wipe"><summary>Wipe between before and now</summary>
   <div class="wipebox"><img src="%s" alt="before"><div class="wipetop"><img src="%s" alt="now"></div></div>
   <input type="range" min="0" max="100" value="50" aria-label="Move to compare before and now"></details>""" % (base, cur)
    return """<article class="card issue %s" data-st="%s">
 <div class="ih"><h3>%s · %s <span class="muted">%s</span></h3><span class="pill %s">%s %s</span><span class="count">%.3f %% of the page differs (%s pixels)</span></div>
 <dl class="facts"><dt>Page</dt><dd><a href="%s">%s</a></dd>%s%s</dl>%s
 <div class="trio">
  <figure><figcaption>Before (baseline)</figcaption>%s</figure>
  <figure><figcaption>Now</figcaption>%s</figure>
  <figure><figcaption>Difference - changed parts in red</figcaption>%s</figure>
 </div>%s
 <div class="next"><b>What to do</b><ul>
  <li><b>Change was meant</b> (new design, new text): approve it so it becomes the new baseline -
   <code>%s</code></li>
  <li><b>Change was not meant</b>: it is a visual bug - report it with <code>/qa-toolkit:bug</code> (attach the difference picture).</li>
 </ul></div>
</article>""" % (
        css, esc(r["status"]), esc(r["page"]), esc(r["size"]), esc(r["viewport"]), css, ICON_OF.get(r["status"], ""), esc(r["status"]),
        r.get("changed_pct", 0), "{:,}".format(r.get("changed_pixels", 0)), esc(r["url"]), esc(r["url"]),
        "<dt>Where</dt><dd>%s</dd>" % esc(where) if where else "", size_line, warn,
        '<img src="%s" alt="baseline">' % base if base else '<div class="noimg">missing</div>',
        '<img src="%s" alt="now">' % cur if cur else '<div class="noimg">missing</div>',
        '<img src="%s" alt="difference">' % diff if diff else '<div class="noimg">missing</div>',
        slider, approve_cmd(data, r))


def failed_card(r):
    return """<article class="card issue crit" data-st="Could not open">
 <div class="ih"><h3>%s · %s <span class="muted">%s</span></h3><span class="pill crit">⛔ Could not open</span></div>
 <dl class="facts"><dt>Page</dt><dd><a href="%s">%s</a></dd><dt>Why</dt><dd>%s</dd></dl>
 <p class="checknote">Check the address, that the site is up, and (for pages behind a login) that the saved sign-in is still valid.</p>
</article>""" % (esc(r["page"]), esc(r["size"]), esc(r["viewport"]), esc(r["url"]), esc(r["url"]), esc(r.get("error", "")))


def grid(data):
    sizes = [s["name"] for s in data.get("sizes", [])]
    pages = []
    for r in data["results"]:
        if r["page"] not in pages:
            pages.append(r["page"])
    by = {(r["page"], r["size"]): r for r in data["results"]}
    head = "".join("<th>%s</th>" % esc(s) for s in sizes)
    rows = []
    for p in pages:
        cells = []
        for s in sizes:
            r = by.get((p, s))
            if not r:
                cells.append("<td>-</td>")
                continue
            pct = " <span class=\"muted\">%.3f %%</span>" % r["changed_pct"] if "changed_pct" in r else ""
            why = '<br><span class="muted small">%s</span>' % esc(r["approved_reason"]) if r.get("approved_reason") else ""
            cells.append('<td><span class="pill %s">%s %s</span>%s%s</td>' % (CSS_OF[r["status"]], ICON_OF[r["status"]], esc(r["status"]), pct, why))
        url = next((r["url"] for r in data["results"] if r["page"] == p), "")
        rows.append('<tr><td><b>%s</b><br><span class="muted small">%s</span></td>%s</tr>' % (esc(p), esc(url), "".join(cells)))
    return "<thead><tr><th>Page</th>%s</tr></thead><tbody>%s</tbody>" % (head, "".join(rows))


def thumbs(data):
    items = [r for r in data["results"] if r["status"] in ("Same", "New", "Approved")]
    if not items:
        return ""
    cells = "".join('<figure class="thumb"><img src="%s" alt="%s" loading="lazy"><figcaption>%s %s · %s</figcaption></figure>' % (
        picture(r.get("current"), 360, 70), esc(r["page"]), ICON_OF[r["status"]], esc(r["page"]), esc(r["size"])) for r in items)
    return """<section><h2>Pages that look the same, were approved, or got a new baseline</h2>
  <p class="lead">Small pictures of this run, for a quick look. New baselines are saved in <code>%s</code> - commit them so the team compares against the same pictures.</p>
  <div class="thumbs">%s</div></section>""" % (esc(data.get("baseline_dir", "")), cells)


def same_rule(data):
    rule = "Same = up to %s pixels differ" % data.get("max_pixels", 0)
    if data.get("threshold_pct"):
        rule += " or %s %% of the page" % data["threshold_pct"]
    return rule


def build_html(data):
    vcss, word, reason = verdict(data)
    try:
        when = datetime.datetime.fromisoformat(data["started"]).strftime("%d %b %Y, %H:%M")
    except ValueError:
        when = data["started"]
    sizes = ", ".join("%s %dx%d" % (s["name"], s["width"], s["height"]) for s in data.get("sizes", []))
    npages = len({r["page"] for r in data["results"]})
    meta = "".join("<span>%s</span>" % esc(x) for x in [
        when, "%d page%s" % (npages, "" if npages == 1 else "s"), sizes, data.get("browser", ""),
        "signed in" if data.get("signed_in") else "signed out", same_rule(data)])
    counts = data.get("counts", {})
    kpis = "".join('<div class="kpi %s"><div class="k-lbl">%s %s</div><div class="k-num">%d</div><div class="k-sub">%s</div></div>' % (
        s[1], s[2], s[0], counts.get(s[0], 0), esc(s[3])) for s in STATUS)
    review = sorted([r for r in data["results"] if r["status"] in ("Changed", "Size changed", "Could not open")],
                    key=lambda r: (ORDER[r["status"]], -r.get("changed_pct", 0)))
    cards = "".join(failed_card(r) if r["status"] == "Could not open" else change_card(data, r) for r in review)
    if not cards:
        cards = '<div class="card empty">✅ Nothing to review - no page looks different from its baseline.</div>'
    masks = ", ".join("<code>%s</code>" % esc(m) for m in data.get("masks") or []) or "none"
    return (TEMPLATE.replace("$title", esc(data["title"])).replace("$meta", meta).replace("$vcss", vcss)
            .replace("$vword", esc(word)).replace("$vreason", esc(reason)).replace("$kpis", kpis)
            .replace("$cards", cards).replace("$grid", grid(data)).replace("$thumbs", thumbs(data)).replace("$masks", masks)
            .replace("$generated", datetime.datetime.now().strftime("%d %b %Y %H:%M")))


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Visual check - $title</title>
<style>
 :root {
  --bg:#f3f4f1; --surface:#fcfcfb; --ink:#0b0b0b; --ink2:#52514e; --ink3:#6f6e69; --line:#e1e0d9;
  --ring:rgba(11,11,11,.10); --shadow:0 1px 2px rgba(0,0,0,.05), 0 4px 16px rgba(0,0,0,.04);
  --good:#0ca30c; --good-bg:#e6f5e6; --warn:#fab219; --warn-bg:#fdf3dc; --serious:#ec835a; --serious-bg:#fbeae2;
  --crit:#d03b3b; --crit-bg:#f8e3e3; --none:#c3c2b7; --none-bg:#efeee9; --accent:#2a78d6; --hero:#0f1b2d; --hero2:#1d3557;
 }
 @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg:#121211; --surface:#1a1a19; --ink:#f0efec; --ink2:#c3c2b7; --ink3:#9a998f; --line:#2c2c2a;
  --ring:rgba(255,255,255,.10); --shadow:none; --good-bg:#14301a; --warn-bg:#352a10; --serious-bg:#3a2218;
  --crit-bg:#3a1a1a; --none:#4a4a46; --none-bg:#242422; --accent:#3987e5; --hero:#0b1422; --hero2:#16294a; } }
 * { box-sizing:border-box; }
 body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 -apple-system, "Segoe UI", Roboto, Arial, sans-serif; }
 a { color:var(--accent); word-break:break-all; }
 code { font:12.5px ui-monospace, Menlo, monospace; background:var(--none-bg); padding:1px 5px; border-radius:5px; word-break:break-all; }
 .wrap { max-width:1160px; margin:0 auto; padding:0 16px; } .muted { color:var(--ink3); font-weight:400; } .small { font-size:12.5px; }
 h2 { font-size:22px; margin:0 0 4px; } .lead { color:var(--ink2); margin:0 0 14px; } section { padding:30px 0 4px; }
 .card { background:var(--surface); border:1px solid var(--ring); border-radius:14px; box-shadow:var(--shadow); }
 header.hero { background:linear-gradient(135deg, var(--hero), var(--hero2)); color:#f4f6fb; padding:30px 0 34px; }
 .eyebrow { text-transform:uppercase; letter-spacing:.14em; font-size:12px; opacity:.75; font-weight:600; }
 .hero h1 { font-size:32px; margin:4px 0 10px; }
 .meta { display:flex; flex-wrap:wrap; gap:8px; }
 .meta span { background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.14); padding:4px 10px; border-radius:999px; font-size:13px; }
 .verdict { margin-top:16px; display:inline-flex; gap:12px; align-items:flex-start; padding:12px 16px; border-radius:12px;
   background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.16); max-width:760px; }
 .vdot { width:14px; height:14px; border-radius:50%; margin-top:5px; flex:none; box-shadow:0 0 0 4px rgba(255,255,255,.12); }
 .verdict.fail .vdot { background:var(--crit); } .verdict.warnv .vdot { background:var(--warn); }
 .verdict.blocked .vdot { background:var(--none); } .verdict.pass .vdot { background:var(--good); }
 .vh { font-weight:800; font-size:18px; letter-spacing:.02em; } .vr { opacity:.9; font-size:14px; }
 .kpis { display:grid; grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); gap:12px; margin-top:22px; }
 .kpi { background:var(--surface); border:1px solid var(--ring); border-radius:14px; padding:14px 16px 14px 18px; position:relative; overflow:hidden; box-shadow:var(--shadow); }
 .kpi::before { content:""; position:absolute; left:0; top:0; bottom:0; width:4px; background:var(--line); }
 .kpi.crit::before { background:var(--crit); } .kpi.serious::before { background:var(--serious); } .kpi.warn::before { background:var(--warn); }
 .kpi.none::before { background:var(--none); } .kpi.good::before { background:var(--good); }
 .k-lbl { color:var(--ink2); font-size:13px; font-weight:600; } .k-num { font-size:32px; font-weight:800; font-variant-numeric:tabular-nums; } .k-sub { color:var(--ink3); font-size:12.5px; }
 .pill { display:inline-flex; gap:5px; align-items:center; font-size:12.5px; font-weight:600; padding:2px 9px; border-radius:999px; white-space:nowrap; }
 .pill.good { background:var(--good-bg); } .pill.crit { background:var(--crit-bg); } .pill.serious { background:var(--serious-bg); }
 .pill.warn { background:var(--warn-bg); } .pill.none { background:var(--none-bg); }
 .issue { padding:16px 20px; margin-bottom:16px; border-left:4px solid var(--line); }
 .issue.crit { border-left-color:var(--crit); } .issue.serious { border-left-color:var(--serious); } .issue.warn { border-left-color:var(--warn); }
 .ih { display:flex; flex-wrap:wrap; gap:10px; align-items:center; } .ih h3 { margin:0; font-size:17px; flex:1; min-width:220px; }
 .count { color:var(--ink3); font-size:13px; font-variant-numeric:tabular-nums; }
 .facts { margin:10px 0 0; display:grid; grid-template-columns:90px 1fr; gap:4px 12px; font-size:14px; } dt { color:var(--ink3); font-weight:600; } dd { margin:0; }
 .trio { display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:12px; margin-top:14px; }
 figure { margin:0; } figcaption { font-size:12.5px; color:var(--ink2); font-weight:600; margin-bottom:4px; }
 .trio img { width:100%; max-height:520px; object-fit:contain; object-position:top; border-radius:8px; border:1px solid var(--line); background:#fff; cursor:zoom-in; }
 .trio img.big { max-height:none; cursor:zoom-out; }
 .noimg { padding:30px; text-align:center; color:var(--ink3); border:1px dashed var(--line); border-radius:8px; }
 .checknote { font-size:13.5px; color:var(--ink2); margin:10px 0 0; }
 details { margin-top:12px; font-size:14px; } summary { cursor:pointer; color:var(--ink2); font-weight:600; }
 .wipebox { position:relative; margin-top:8px; max-width:900px; border:1px solid var(--line); border-radius:8px; overflow:hidden; background:#fff; }
 .wipebox img { display:block; width:100%; }
 .wipetop { position:absolute; inset:0 auto 0 0; width:50%; overflow:hidden; border-right:2px solid var(--crit); }
 .wipetop img { max-width:none; }
 .wipe input { width:100%; max-width:900px; margin-top:6px; }
 .next { margin-top:14px; font-size:14px; } .next ul { margin:4px 0 0; padding-left:20px; } .next li { margin:4px 0; }
 .empty { padding:16px 20px; }
 .tablewrap { overflow-x:auto; } table { width:100%; border-collapse:collapse; font-size:13.5px; }
 th { text-align:left; font-size:12.5px; color:var(--ink2); padding:10px; border-bottom:1px solid var(--line); }
 td { padding:10px; border-bottom:1px solid var(--line); vertical-align:top; }
 .thumbs { display:grid; grid-template-columns:repeat(auto-fill, minmax(180px, 1fr)); gap:12px; }
 .thumb img { width:100%; height:220px; object-fit:cover; object-position:top; border-radius:8px; border:1px solid var(--line); background:#fff; }
 .thumb figcaption { font-weight:400; margin-top:4px; }
 .note { padding:16px 20px; } .note ul { margin:6px 0 0; padding-left:20px; } .note li { margin:4px 0; }
 footer { color:var(--ink3); font-size:12.5px; padding:30px 0 40px; }
 @media (max-width:760px) { .trio { grid-template-columns:1fr; } .hero h1 { font-size:24px; } .facts { grid-template-columns:1fr; } }
</style></head><body>
<header class="hero"><div class="wrap">
 <div class="eyebrow">Visual check</div>
 <h1>$title</h1>
 <div class="meta">$meta</div>
 <div class="verdict $vcss"><span class="vdot"></span><div><div class="vh">$vword</div><div class="vr">$vreason</div></div></div>
</div></header>
<main class="wrap">
 <div class="kpis">$kpis</div>
 <section><h2>To review</h2>
  <p class="lead">Each screenshot that looks different from its baseline, biggest change first. Click a picture to see it full size.</p>
  $cards</section>
 <section><h2>All pages and screen sizes</h2>
  <div class="tablewrap card"><table>$grid</table></div></section>
 $thumbs
 <section><div class="card note"><b>How to read this - and what it does not cover</b><ul>
  <li>Each page is compared pixel by pixel with its baseline (the saved "how it should look" picture). Tiny colour noise is ignored; anything else counts.</li>
  <li><b>A change is not automatically a bug.</b> A person decides: approve it if it was meant, report it if not. The toolkit never approves a change by itself.</li>
  <li>Parts that change on every visit were covered with a grey box: $masks.</li>
  <li>Only what is on screen when the page loads is compared - menus, dialogs and later steps need their own page entry.</li>
  <li>Compare in the same browser on the same kind of computer as the baseline; fonts draw slightly differently on other systems.</li>
 </ul></div></section>
 <footer>Made by qa-toolkit · $generated</footer>
</main>
<script>
 document.querySelectorAll(".trio img").forEach(function (im) {
  im.addEventListener("click", function () { im.classList.toggle("big"); });
 });
 document.querySelectorAll(".wipe").forEach(function (d) {
  var top = d.querySelector(".wipetop"), base = d.querySelector(".wipebox > img"), r = d.querySelector("input");
  function size() { top.querySelector("img").style.width = base.clientWidth + "px"; }
  r.addEventListener("input", function () { top.style.width = r.value + "%"; });
  d.addEventListener("toggle", size); window.addEventListener("resize", size);
 });
</script>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description="Build the visual check report")
    ap.add_argument("--out", default=os.path.join("reports", "visual"))
    args = ap.parse_args()
    src = os.path.join(args.out, "visual-results.json")
    if not os.path.isfile(src):
        sys.exit("No %s - run visual_check.py first." % src)
    with open(src) as f:
        data = json.load(f)
    page = os.path.join(args.out, "visual-report.html")
    with open(page, "w", encoding="utf-8") as f:
        f.write(build_html(data))
    _, word, reason = verdict(data)
    print("Verdict: %s - %s" % (word, reason))
    print("Report written: " + os.path.abspath(page))


if __name__ == "__main__":
    main()
