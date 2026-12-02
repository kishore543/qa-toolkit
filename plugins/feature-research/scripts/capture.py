"""Evidence capture for /feature-research - public pages only, read-only, light.

    python3 <plugin>/scripts/capture.py --out research/<feature>/evidence \
        "TalentLMS=https://help.talentlms.com/hc/en-us/articles/..." \
        "TalentLMS=https://help.talentlms.com/hc/en-us/articles/..."   (same name = same product, more pages)

For every page:
  1. Checks robots.txt - if the site asks robots not to read the page, it is skipped (said so).
  2. Opens it in a normal browser window size, waits, reads it. Nothing is clicked, typed or submitted.
     A page that turns out to be a login / sign-up wall is recorded as "login wall" and left alone.
  3. Saves: page-N.png (screenshot of the top of the page, up to 4000 px tall),
            page-N.txt (the main text, for reading and quoting),
            shot-N-M.png (the page's own screenshots / figures - the real screens of the product, max 12 per page).
Per product it also makes contact-sheet.png - all its screens as numbered thumbnails on one picture,
so a person (or the AI) can look at everything at once and then open the ones that matter.

Writes <out>/capture.json (what was saved, from where, when). Waits 2 seconds between pages.
These files are evidence for INTERNAL research - never republish another product's screenshots or text.
"""
import argparse
import datetime
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import urllib.robotparser

AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
ROBOTS_AGENT = "feature-research"


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "product"


_robots = {}


def robots_ok(url):
    p = urllib.parse.urlparse(url)
    root = "%s://%s" % (p.scheme, p.netloc)
    if root not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(root + "/robots.txt", headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=10) as r:
                rp.parse(r.read().decode("utf-8", "replace").splitlines())
        except Exception:
            rp = None  # no robots.txt (or unreachable) = no rules
        _robots[root] = rp
    rp = _robots[root]
    return True if rp is None else rp.can_fetch(ROBOTS_AGENT, url)


MAIN_TEXT_JS = r"""
() => {
  const pick = document.querySelector('article, [role=main], main, .article-body, .post-body, #content') || document.body;
  const imgs = [...pick.querySelectorAll('img')]
     .filter(i => i.naturalWidth >= 200 && i.naturalHeight >= 120)
     .map(i => ({src: i.currentSrc || i.src, alt: (i.alt || '').trim().slice(0, 120), w: i.naturalWidth, h: i.naturalHeight}));
  const pw = document.querySelector('input[type=password]');
  const text = pick.innerText.replace(/\n{3,}/g, '\n\n').trim();
  return {title: document.title, text, imgs, password: !!pw, words: text.split(/\s+/).length};
}
"""


def contact_sheet(paths, out_path, cols=4, cell=360):
    from PIL import Image, ImageDraw
    if not paths:
        return False
    thumbs = []
    for p in paths:
        try:
            im = Image.open(p).convert("RGB")
        except Exception:
            continue
        im.thumbnail((cell, cell))
        thumbs.append((os.path.basename(p), im))
    if not thumbs:
        return False
    rows = (len(thumbs) + cols - 1) // cols
    label_h = 22
    sheet = Image.new("RGB", (cols * (cell + 10) + 10, rows * (cell + label_h + 10) + 10), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(thumbs):
        x = 10 + (i % cols) * (cell + 10)
        y = 10 + (i // cols) * (cell + label_h + 10)
        d.rectangle([x, y, x + cell, y + label_h], fill=(30, 30, 30))
        d.text((x + 6, y + 5), name, fill=(255, 255, 255))
        sheet.paste(im, (x, y + label_h))
    sheet.save(out_path)
    return True


def main():
    ap = argparse.ArgumentParser(description="Capture public pages as evidence for feature research (read-only)")
    ap.add_argument("pages", nargs="+", help='"Product=URL" (repeat a product name for more of its pages)')
    ap.add_argument("--out", required=True, help="evidence folder, e.g. research/<feature>/evidence")
    ap.add_argument("--max-shots", type=int, default=12, help="most figures to keep per page (default 12)")
    args = ap.parse_args()

    items = []
    for raw in args.pages:
        if "=" not in raw or raw.startswith("http"):
            sys.exit('Give each page as "Product=URL": %s' % raw)
        name, url = raw.split("=", 1)
        if urllib.parse.urlparse(url.strip()).scheme not in ("http", "https"):
            sys.exit("Not a web address: %s" % url)
        items.append((name.strip(), url.strip()))

    from playwright.sync_api import sync_playwright
    os.makedirs(args.out, exist_ok=True)
    log = {"captured": datetime.datetime.now().isoformat(timespec="seconds"), "products": {}}
    counters = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1366, "height": 900}, user_agent=AGENT, device_scale_factor=1)
        page = ctx.new_page()

        def block_writes(route):  # read-only: nothing is ever sent except page loads
            if route.request.method not in ("GET", "HEAD", "OPTIONS"):
                return route.abort()
            return route.continue_()
        page.route("**/*", block_writes)

        for i, (name, url) in enumerate(items):
            slug = slugify(name)
            folder = os.path.join(args.out, slug)
            os.makedirs(folder, exist_ok=True)
            n = counters[slug] = counters.get(slug, 0) + 1
            entry = {"url": url, "page": n}
            prod = log["products"].setdefault(slug, {"name": name, "pages": []})
            print("%s page %d: %s" % (name, n, url), flush=True)
            if not robots_ok(url):
                entry["status"] = "skipped - robots.txt asks robots not to read it"
                print("  skipped (robots.txt)", flush=True)
                prod["pages"].append(entry)
                continue
            if i:
                time.sleep(2)
            try:
                try:
                    page.goto(url, wait_until="networkidle", timeout=40000)
                except Exception:
                    page.goto(url, wait_until="load", timeout=40000)
                page.wait_for_timeout(1500)
                info = page.evaluate(MAIN_TEXT_JS)
                entry.update(final_url=page.url, title=info["title"], words=info["words"])
                if info["words"] < 30:
                    entry["status"] = "almost empty (%d words) - probably a bot check or a page built later by script; use another source" % info["words"]
                    print("  " + entry["status"], flush=True)
                    prod["pages"].append(entry)
                    continue
                if info["password"] and info["words"] < 250:
                    entry["status"] = "login wall - left alone"
                    print("  login wall - left alone", flush=True)
                    prod["pages"].append(entry)
                    continue
                shot = os.path.join(folder, "page-%d.png" % n)
                if page.evaluate("document.documentElement.scrollHeight") <= 4000:
                    page.screenshot(path=shot, full_page=True)
                else:  # very long page: keep the top 4000 px
                    page.screenshot(path=shot, full_page=True, clip={"x": 0, "y": 0, "width": 1366, "height": 4000})
                with open(os.path.join(folder, "page-%d.txt" % n), "w", encoding="utf-8") as f:
                    f.write("Source: %s\nTitle: %s\nCaptured: %s\n\n%s\n" % (page.url, info["title"], log["captured"], info["text"]))
                saved = []
                for m, img in enumerate(info["imgs"][:args.max_shots], 1):
                    try:
                        resp = ctx.request.get(img["src"], timeout=20000)
                        if not resp.ok:
                            continue
                        from PIL import Image
                        im = Image.open(io.BytesIO(resp.body())).convert("RGB")
                        path = os.path.join(folder, "shot-%d-%d.png" % (n, m))
                        im.save(path)
                        saved.append({"file": os.path.basename(path), "alt": img["alt"], "size": "%dx%d" % (im.width, im.height)})
                    except Exception:
                        continue
                entry.update(status="ok", screenshot=os.path.basename(shot), text="page-%d.txt" % n, shots=saved)
                print("  ok - %d words, %d screens saved" % (info["words"], len(saved)), flush=True)
            except Exception as e:
                entry["status"] = "could not open: %s" % str(e).splitlines()[0][:200]
                print("  " + entry["status"], flush=True)
            prod["pages"].append(entry)
        browser.close()

    for slug, prod in log["products"].items():
        folder = os.path.join(args.out, slug)
        shots = sorted([os.path.join(folder, s["file"]) for pg in prod["pages"] for s in pg.get("shots", [])])
        if contact_sheet(shots, os.path.join(folder, "contact-sheet.png")):
            prod["contact_sheet"] = "contact-sheet.png"
    with open(os.path.join(args.out, "capture.json"), "w") as f:
        json.dump(log, f, indent=1)
    ok = sum(1 for pr in log["products"].values() for pg in pr["pages"] if pg.get("status") == "ok")
    total = sum(len(pr["pages"]) for pr in log["products"].values())
    print("\nDone: %d of %d pages captured. Details: %s" % (ok, total, os.path.join(args.out, "capture.json")))


if __name__ == "__main__":
    main()
