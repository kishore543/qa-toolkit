"""Build the /feature-research report - one HTML file that opens offline.

    python3 <plugin>/scripts/build_report.py research/<feature-slug>

Reads   report.md (written in Steps 6-7), comparison.md, fit.md, brief.md, evidence/capture.json
Writes  sources.md   - every captured page: product, title, link, date, status
        report.html  - the report, then comparison / fit / brief as fold-out sections, then the sources

Markdown supported: # headings, paragraphs, - and 1. lists, | tables |, > quotes, **bold**, *italic*,
`code`, [links](url), ``` code blocks. Two special blocks:
  ```flow     one step per line "Role | what happens" - drawn as steps with a coloured role label
  ```sketch   a plain-text screen wireframe - drawn as a framed screen
Tags [Seen] [From docs] [Guessed] [Our rule] become coloured badges.
Internal research only - never publish the HTML (it quotes other products' pages).
"""
import datetime
import html
import json
import os
import re
import sys

TAGS = {"Seen": "seen", "From docs": "docs", "Guessed": "guess", "Our rule": "rule", "Not found": "none"}
ROLE_COLOURS = ["#2563eb", "#7c3aed", "#0d9488", "#c2410c", "#be185d"]


def inline(text):
    t = html.escape(text, quote=False)
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return "\x00%d\x00" % (len(codes) - 1)
    t = re.sub(r"`([^`]+)`", keep, t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (m.group(2).replace('"', "%22"), m.group(1)), t)
    for word, cls in TAGS.items():
        t = t.replace("[%s]" % word, '<span class="tag %s">%s</span>' % (cls, word))
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: "<code>%s</code>" % codes[int(m.group(1))], t)
    return t


def flow_block(lines, roles):
    out = ['<ol class="flow">']
    for ln in lines:
        if not ln.strip():
            continue
        role, _, step = ln.partition("|")
        role, step = role.strip(), step.strip()
        if not step:
            role, step = "", role
        if role and role not in roles:
            roles[role] = ROLE_COLOURS[len(roles) % len(ROLE_COLOURS)]
        branch = " branch" if step.lower().startswith("if ") else ""
        pill = '<span class="role" style="background:%s">%s</span>' % (roles[role], html.escape(role)) if role else ""
        out.append('<li class="step%s">%s<span>%s</span></li>' % (branch, pill, inline(step)))
    out.append("</ol>")
    return "\n".join(out)


def md_to_html(md, roles):
    lines = md.splitlines()
    out, i = [], 0
    para = []

    def flush():
        if para:
            out.append("<p>%s</p>" % inline(" ".join(para)))
            para.clear()

    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith("<!--"):  # skip comments
            while i < len(lines) and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        if s.startswith("```"):
            flush()
            kind = s[3:].strip()
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            if kind == "flow":
                out.append(flow_block(body, roles))
            elif kind == "sketch":
                title = body[0].strip() if body and body[0].startswith("#") else ""
                if title:
                    body = body[1:]
                out.append('<figure class="sketch">%s<pre>%s</pre></figure>' % (
                    "<figcaption>%s</figcaption>" % html.escape(title.lstrip("# ")) if title else "",
                    html.escape("\n".join(body))))
            else:
                out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(body)))
            continue
        m = re.match(r"(#{1,4})\s+(.*)", s)
        if m:
            flush()
            n = len(m.group(1))
            text = m.group(2)
            anchor = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            out.append('<h%d id="%s">%s</h%d>' % (n, anchor, inline(text), n))
            i += 1
            continue
        if s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            head, body = cells[0], [c for c in cells[1:] if not all(re.fullmatch(r":?-{2,}:?", x or "--") for x in c)]
            t = ["<div class='tw'><table><thead><tr>%s</tr></thead><tbody>" % "".join("<th>%s</th>" % inline(c) for c in head)]
            for r in body:
                t.append("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r))
            t.append("</tbody></table></div>")
            out.append("".join(t))
            continue
        if re.match(r"([-*]|\d+\.)\s+", s):
            flush()
            ordered = bool(re.match(r"\d+\.", s))
            items = []
            while i < len(lines) and lines[i].strip():
                cur = lines[i].strip()
                mm = re.match(r"([-*]|\d+\.)\s+(.*)", cur)
                if mm:
                    items.append(mm.group(2))
                elif items:
                    items[-1] += " " + cur
                else:
                    break
                i += 1
            tag = "ol" if ordered else "ul"
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % inline(x) for x in items), tag))
            continue
        if s.startswith(">"):
            flush()
            q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>%s</blockquote>" % inline(" ".join(q)))
            continue
        if not s:
            flush()
        else:
            para.append(s)
        i += 1
    flush()
    return "\n".join(out)


def read(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    return None


def write_sources(folder):
    cap = read(os.path.join(folder, "evidence", "capture.json"))
    lines = ["# Sources", ""]
    if not cap:
        lines.append("No `evidence/capture.json` found - Step 3 was not run.")
    else:
        log = json.loads(cap)
        day = log.get("captured", "")[:10]
        lines += ["Captured %s with `capture.py` (public pages only, read-only). Internal research - do not republish." % day, "",
                  "| # | Product | Page | Status |", "|---|---|---|---|"]
        n = 0
        for prod in log["products"].values():
            for pg in prod["pages"]:
                n += 1
                title = (pg.get("title") or pg["url"]).split(" – ")[0].split(" - ")[0].replace("|", "/")[:90]
                status = pg.get("status", "?")
                status = "ok" if status == "ok" else status.split(" - ")[0]
                lines.append("| %d | %s | [%s](%s) | %s |" % (n, prod["name"], title, pg.get("final_url", pg["url"]), status))
    with open(os.path.join(folder, "sources.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return "\n".join(lines)


CSS = """
:root{--bg:#f7f7f5;--card:#fff;--ink:#1f2328;--muted:#5b6370;--line:#e3e3df;--accent:#2563eb;--soft:#eef2ff}
@media (prefers-color-scheme:dark){:root{--bg:#16181c;--card:#1f2228;--ink:#e8e8e6;--muted:#a0a6b0;--line:#33373f;--accent:#7aa2ff;--soft:#232a3d}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:1000px;margin:0 auto;padding:24px 16px 60px}
header{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px 24px;margin-bottom:20px}
header h1{margin:0 0 4px;font-size:24px}header p{margin:0;color:var(--muted)}
section,details{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:8px 24px 18px;margin-bottom:16px}
details summary{cursor:pointer;font-weight:600;padding:12px 0;font-size:16px}
h1{font-size:22px}h2{font-size:19px;margin-top:26px;border-bottom:1px solid var(--line);padding-bottom:4px}h3{font-size:16px}
a{color:var(--accent)}code{background:var(--soft);padding:1px 5px;border-radius:4px;font-size:13px}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13.5px;margin:10px 0}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:var(--soft)}
blockquote{margin:12px 0;padding:8px 14px;border-left:4px solid var(--accent);background:var(--soft);border-radius:0 8px 8px 0}
.tag{display:inline-block;font-size:11.5px;font-weight:600;padding:1px 7px;border-radius:10px;color:#fff;vertical-align:1px}
.tag.seen{background:#15803d}.tag.docs{background:#2563eb}.tag.guess{background:#b45309}.tag.rule{background:#7c3aed}.tag.none{background:#6b7280}
.flow{list-style:none;counter-reset:s;padding:0;margin:14px 0}
.flow .step{counter-increment:s;position:relative;display:flex;gap:10px;align-items:flex-start;padding:9px 12px 9px 44px;margin:0 0 18px;border:1px solid var(--line);border-radius:10px;background:var(--card)}
.flow .step:before{content:counter(s);position:absolute;left:12px;top:9px;width:22px;height:22px;border-radius:50%;background:var(--soft);text-align:center;font-size:12px;line-height:22px;font-weight:700}
.flow .step:not(:last-child):after{content:"";position:absolute;left:22px;bottom:-18px;height:18px;border-left:2px solid var(--line)}
.flow .step.branch{margin-left:36px;border-style:dashed}
.role{color:#fff;font-size:12px;font-weight:600;padding:2px 9px;border-radius:10px;white-space:nowrap}
.sketch{margin:14px 0;border:2px solid var(--line);border-radius:10px;overflow:hidden}
.sketch figcaption{background:var(--soft);padding:6px 12px;font-weight:600;font-size:13px}
.sketch pre{margin:0;padding:14px;overflow-x:auto;font:13px/1.45 ui-monospace,Menlo,monospace}
pre{overflow-x:auto}footer{color:var(--muted);font-size:12.5px;text-align:center}
@media print{details{display:block}details>*{display:block}}
"""


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: build_report.py research/<feature-slug>")
    folder = sys.argv[1].rstrip("/")
    report = read(os.path.join(folder, "report.md"))
    if not report:
        sys.exit("No report.md in %s - write it first (Steps 6-7)." % folder)
    sources = write_sources(folder)
    roles = {}
    title = next((l[2:].strip() for l in report.splitlines() if l.startswith("# ")), "Feature research")
    body = report.split("\n", 1)[1] if report.startswith("# ") else report
    parts = ['<section>%s</section>' % md_to_html(body, roles)]
    for name, label in (("fit.md", "Fit to our customers (Step 5)"), ("comparison.md", "Full comparison and scores (Step 4)"),
                        ("evidence/README.md", "Evidence summary (Step 3)"), ("brief.md", "Brief (Step 1)")):
        md = read(os.path.join(folder, name))
        if md:
            md = re.sub(r"^# .*\n", "", md, count=1)
            parts.append("<details><summary>%s</summary>%s</details>" % (label, md_to_html(md, roles)))
    parts.append("<details><summary>Sources (%d pages)</summary>%s</details>" % (
        sources.count("\n| ") - 1 if "| # |" in sources else 0, md_to_html(re.sub(r"^# .*\n", "", sources), roles)))
    now = datetime.datetime.now().strftime("%d %b %Y %H:%M")
    page = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title><style>%s</style></head><body><main>
<header><h1>%s</h1><p>Feature research &middot; built %s &middot; internal use only - contains material from other products' public pages</p></header>
%s
<footer>Tags: <span class="tag seen">Seen</span> on a screen &middot; <span class="tag docs">From docs</span> text only &middot;
<span class="tag guess">Guessed</span> not shown &middot; <span class="tag rule">Our rule</span> from our customer profile, no product shows it</footer>
</main></body></html>""" % (html.escape(title), CSS, inline(title), now, "\n".join(parts))
    out = os.path.join(folder, "report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("Wrote %s and %s" % (out, os.path.join(folder, "sources.md")))


if __name__ == "__main__":
    main()
