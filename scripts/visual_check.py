"""Visual regression check - does any page LOOK different from the saved baseline? Read-only.

    python3 <toolkit>/scripts/visual_check.py "Login=https://qa.example.com/login" "Home=https://qa.example.com/"
    python3 <toolkit>/scripts/visual_check.py --state .auth/state.json "Dashboard=https://qa.example.com/home"
    python3 <toolkit>/scripts/visual_check.py --mask ".clock" --mask "img.avatar" "Home=https://qa.example.com/"

For every page and every screen size (default: desktop 1280x800 and phone 390x844):
  1. Opens the page, waits until it settles, switches off animations and the blinking text cursor.
  2. Covers the parts that change on every visit (dates, avatars ... given with --mask or in
     qa-toolkit.yaml under visual: mask:) with a solid box, so they never cause false alarms.
  3. Takes a full-page screenshot.
  4. No baseline yet -> saves it as the baseline ("New"). Baseline exists -> compares pixel by pixel:
       Same          at most --max-pixels pixels differ (default 0 - an unchanged page differs by 0 pixels on
                     the same computer; a full stop is ~5 pixels, a letter ~30-50). If an unchanged page keeps
                     showing a few changed pixels (e.g. baselines made on another computer), raise --max-pixels.
       Changed       more than that; a diff picture marks every changed pixel in red
       Size changed  the page got taller / shorter / wider (also gets a diff picture)
  An existing baseline is NEVER replaced by a check run. A PERSON looks at the report, then:
    python3 <toolkit>/scripts/visual_check.py --approve home-phone --reason "new button colour (ticket ABC-12)"
  copies the last run's screenshot over that baseline, keeps the old one in <out>/replaced/ and logs it in
  visual/baseline/approvals.log.

Nothing is clicked, typed or submitted. Only sites in qa-toolkit.yaml allowed_hosts are opened.
Pages behind a login: --state with a saved sign-in (make one with --save-state: YOU sign in).

Baselines: visual/baseline/<browser>/<page>-<size>.png (commit them - they are the team's "how it should look").
Results:   <out>/visual-results.json, <out>/current/*.png, <out>/diff/*.png   (default out: reports/visual)
Report:    <out>/visual-report.html (built at the end by visual_report.py)
"""

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_url import check  # noqa: E402  (the same safety guard as the other tools)

DEFAULT_SIZES = "desktop=1280x800,phone=390x844"


def settings():
    if not os.path.isfile("qa-toolkit.yaml"):
        sys.exit("qa-toolkit safety guard: no qa-toolkit.yaml in this folder - nothing is allowed.")
    with open("qa-toolkit.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:60] or "page"


def parse_pages(items):
    pages, seen = [], set()
    for item in items:
        name, url = (item.split("=", 1) if "=" in item and not item.startswith("http") else (None, item))
        name = (name or "").strip() or url.split("://", 1)[-1]
        slug = slugify(name)
        if slug in seen:
            sys.exit("Two pages are both called '%s' - give each page its own name (Name=URL)." % name)
        seen.add(slug)
        pages.append({"name": name, "url": url.strip(), "slug": slug})
    return pages


def parse_sizes(text):
    sizes = []
    for part in text.split(","):
        part = part.strip()
        m = re.fullmatch(r"(?:([A-Za-z0-9_-]+)=)?(\d+)x(\d+)", part)
        if not m:
            sys.exit("Screen size '%s' not understood - use name=WIDTHxHEIGHT, e.g. desktop=1280x800" % part)
        w, h = int(m.group(2)), int(m.group(3))
        sizes.append({"name": m.group(1) or "%dx%d" % (w, h), "width": w, "height": h})
    return sizes


def guard_route(page, conf, blocked):
    def handler(route):
        req = route.request
        if req.is_navigation_request() and req.frame == page.main_frame and not check(req.url, conf)[0]:
            blocked.append(req.url)
            route.abort()
        else:
            route.continue_()
    page.route("**/*", handler)


STEADY_CSS = """
*, *::before, *::after { animation: none !important; transition: none !important; caret-color: transparent !important; }
html { scroll-behavior: auto !important; }
"""


def open_page(page, url, wait_ms):
    try:
        page.goto(url, wait_until="networkidle", timeout=45000)
    except Exception:
        page.goto(url, wait_until="load", timeout=45000)
    page.add_style_tag(content=STEADY_CSS)
    try:
        page.evaluate("document.fonts && document.fonts.ready")
    except Exception:
        pass
    # scroll to the bottom and back so lazy images load, then let the page settle
    page.evaluate("window.scrollTo(0, document.body ? document.body.scrollHeight : 0)")
    page.wait_for_timeout(300)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(wait_ms)


def compare(base_path, cur_path, diff_path, tolerance):
    """Pixel compare. Returns dict with changed %, size info and the box around the changes."""
    from PIL import Image, ImageChops

    a = Image.open(base_path).convert("RGB")
    b = Image.open(cur_path).convert("RGB")
    size_changed = a.size != b.size
    w, h = max(a.width, b.width), max(a.height, b.height)
    if size_changed:  # pad both to the same size; the padded strip counts as changed
        pad = (255, 0, 255)
        a2, b2 = Image.new("RGB", (w, h), pad), Image.new("RGB", (w, h), (0, 255, 0))
        a2.paste(a, (0, 0))
        b2.paste(b, (0, 0))
        a, b = a2, b2

    diff = ImageChops.difference(a, b)
    r, g, bl = diff.split()
    biggest = ImageChops.lighter(ImageChops.lighter(r, g), bl)          # largest colour change per pixel
    mask = biggest.point(lambda v: 255 if v > tolerance else 0)          # ignore tiny anti-aliasing noise
    changed = mask.histogram()[255]
    total = w * h
    box = mask.getbbox()

    # diff picture: the NEW screenshot faded to light grey, every changed pixel tinted red
    faded = b.convert("L").point(lambda v: 150 + v * 100 // 255).convert("RGB")
    tinted = Image.blend(b.convert("L").convert("RGB"), Image.new("RGB", (w, h), (230, 0, 0)), 0.6)  # red, content still readable
    out = Image.composite(tinted, faded, mask)
    if box:  # outline the changed area so even a tiny change (one full stop) is easy to find
        from PIL import ImageDraw
        pad = 8
        ImageDraw.Draw(out).rectangle([max(0, box[0] - pad), max(0, box[1] - pad), min(w - 1, box[2] + pad), min(h - 1, box[3] + pad)],
                                      outline=(230, 0, 0), width=3)
    out.save(diff_path)

    return {
        "changed_pixels": changed,
        "changed_pct": round(100.0 * changed / total, 3) if total else 0.0,
        "size_changed": size_changed,
        "baseline_size": list(Image.open(base_path).size),
        "current_size": list(Image.open(cur_path).size),
        "change_box": list(box) if box else None,
    }


def save_state(path, url, conf):
    if not check(url, conf)[0]:
        sys.exit("qa-toolkit safety guard: %s is not in allowed_hosts." % url)
    from playwright.sync_api import sync_playwright
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=False)
        ctx = b.new_context()
        pg = ctx.new_page()
        pg.goto(url)
        input("\nSign in in the browser window yourself. When you see the signed-in page, press Enter here ... ")
        ctx.storage_state(path=path)
        b.close()
    print("Saved the sign-in to %s - it holds a session cookie: keep it out of git (add it to .gitignore)." % path)


def approve(keys, out_dir, reason):
    """A PERSON accepts changes: the latest screenshot becomes the new baseline. Never automatic."""
    src = os.path.join(out_dir, "visual-results.json")
    if not os.path.isfile(src):
        sys.exit("Nothing to approve: no %s - run the visual check first, look at the report, then approve." % src)
    with open(src) as f:
        data = json.load(f)
    results = data.get("results", [])
    reviewable = ("Changed", "Size changed")
    chosen = []
    for k in keys:
        k = k.strip()
        if "://" in k or "=" in k:
            sys.exit("--approve takes screenshot names from the report (e.g. home-phone), not pages - run the check and the approval separately.")
        hits = [r for r in results if r.get("key") == k or slugify(r.get("page", "")) == k]
        if not hits:
            known = ", ".join(r["key"] for r in results if r.get("status") in reviewable) or "none"
            sys.exit("'%s' is not in the last run. Changed screenshots you can approve: %s" % (k, known))
        for r in hits:
            if r.get("status") in reviewable:
                chosen.append(r)
            elif r.get("status") == "Approved" and len(hits) == 1:
                sys.exit("'%s' is already approved - it is the baseline now." % k)
            elif len(hits) == 1:
                sys.exit("'%s' was %s in the last run - only Changed or Size changed screenshots can be approved." % (k, r.get("status")))
    if not chosen:
        sys.exit("Nothing to approve - those screenshots did not change in the last run, or are already approved.")

    try:
        age = datetime.datetime.now() - datetime.datetime.fromisoformat(data.get("started", ""))
        if age > datetime.timedelta(hours=24):
            print("Note: the last run is %d day(s) old - make sure you looked at THIS report before approving." % max(1, age.days))
    except ValueError:
        pass

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = os.path.join(out_dir, "replaced")
    os.makedirs(backup_dir, exist_ok=True)
    log_lines = []
    for r in chosen:
        cur, base = r.get("current"), r.get("baseline")
        if not cur or not os.path.isfile(cur):
            sys.exit("The screenshot from the last run is missing (%s) - run the check again." % cur)
        if os.path.isfile(base):
            shutil.copyfile(base, os.path.join(backup_dir, "%s-%s.png" % (r["key"], stamp)))
        shutil.copyfile(cur, base)
        meta_path = base[:-4] + ".json"
        meta = {}
        if os.path.isfile(meta_path):
            with open(meta_path) as f:
                meta = json.load(f)
        meta.update({"url": r.get("url"), "masks": data.get("masks") or [],
                     "approved": datetime.datetime.now().isoformat(timespec="seconds"),
                     "approved_change_pct": r.get("changed_pct"), "reason": reason or ""})
        with open(meta_path, "w") as f:
            json.dump(meta, f, indent=1)
        r["status_before_approval"] = r["status"]
        r["status"] = "Approved"
        r["approved_reason"] = reason or ""
        log_lines.append("%s\t%s\t%s\t%.3f%%\t%s" % (datetime.datetime.now().isoformat(timespec="seconds"), r["key"],
                                                  r["status_before_approval"], r.get("changed_pct", 0), reason or "-"))
        print("Approved %s (%.3f %% changed) - it is now the baseline: %s" % (r["key"], r.get("changed_pct", 0), base))

    # audit trail next to the baselines (commit it with them)
    log = os.path.join(os.path.dirname(os.path.dirname(chosen[0]["baseline"])), "approvals.log")
    new_log = not os.path.isfile(log)
    with open(log, "a") as f:
        if new_log:
            f.write("when\tscreenshot\twas\tchanged\treason\n")
        f.write("\n".join(log_lines) + "\n")
    print("Old baselines kept in %s (not needed in git). Logged in %s." % (backup_dir, log))

    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    data["counts"] = counts
    with open(src, "w") as f:
        json.dump(data, f, indent=1)
    sys.stdout.flush()
    subprocess.run([sys.executable, os.path.join(HERE, "visual_report.py"), "--out", out_dir], check=False)


def main():
    ap = argparse.ArgumentParser(description="Visual regression check - compares each page with its saved baseline (read-only)")
    ap.add_argument("pages", nargs="*", help='URLs, or "Name=URL" (the name is used for the baseline file - keep it the same between runs)')
    ap.add_argument("--sizes", default=DEFAULT_SIZES, help="screen sizes, default %s" % DEFAULT_SIZES)
    ap.add_argument("--mask", action="append", default=[], help="CSS selector of a part that changes every visit (repeat for more)")
    ap.add_argument("--max-pixels", type=int, default=0, help="how many pixels may differ and still count as Same (default 0 - a full stop is about 5, a letter 30-50; raise it only if an unchanged page shows tiny differences)")
    ap.add_argument("--threshold", type=float, default=0.0, help="extra allowance: %% of the page that may differ and still count as Same (default 0)")
    ap.add_argument("--tolerance", type=int, default=24, help="how much one pixel's colour may differ (0-255) before it counts (default 24)")
    ap.add_argument("--wait", type=int, default=1000, help="extra milliseconds to let each page settle (default 1000)")
    ap.add_argument("--viewport-only", action="store_true", help="screenshot only the visible screen, not the full page")
    ap.add_argument("--state", help="saved sign-in (Playwright storage state JSON) for pages behind a login")
    ap.add_argument("--save-state", metavar="PATH", help="open a browser, let the person sign in, save the sign-in to PATH")
    ap.add_argument("--browser", default="chromium", choices=["chromium", "firefox", "webkit"])
    ap.add_argument("--baseline-dir", default=os.path.join("visual", "baseline"))
    ap.add_argument("--out", default=os.path.join("reports", "visual"))
    ap.add_argument("--title", default="Visual check")
    ap.add_argument("--approve", nargs="+", metavar="SCREENSHOT",
                    help="accept the change in these screenshots from the last run (e.g. home-phone, or a page name for all its sizes) - "
                         "they become the new baseline. Only after a person has looked at the report.")
    ap.add_argument("--reason", help="with --approve: why the change is fine (goes into visual/baseline/approvals.log)")
    args = ap.parse_args()

    if args.approve:
        if args.pages:
            sys.exit("--approve takes screenshot names, not pages - run the check and the approval separately.")
        approve(args.approve, args.out, args.reason)
        return
    if not args.pages:
        ap.error("give at least one page (Name=URL), or --approve <screenshot>")
    conf = settings()

    if args.save_state:
        save_state(args.save_state, args.pages[0], conf)
        return

    pages = parse_pages(args.pages)
    sizes = parse_sizes(args.sizes)
    for pg in pages:
        ok, why = check(pg["url"], conf)
        if not ok:
            sys.exit("qa-toolkit safety guard BLOCKED %s: %s" % (pg["url"], why))
    masks = list(((conf.get("visual") or {}).get("mask")) or []) + args.mask

    base_dir = os.path.join(args.baseline_dir, args.browser)
    cur_dir = os.path.join(args.out, "current")
    diff_dir = os.path.join(args.out, "diff")
    for d in (cur_dir, diff_dir):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
    os.makedirs(base_dir, exist_ok=True)

    from playwright.sync_api import sync_playwright
    results = []
    with sync_playwright() as p:
        browser = getattr(p, args.browser).launch()
        for pg in pages:
            for size in sizes:
                key = "%s-%s" % (pg["slug"], size["name"])
                label = "%s (%s %dx%d)" % (pg["name"], size["name"], size["width"], size["height"])
                print("Checking %s ..." % label, flush=True)
                opts = {"viewport": {"width": size["width"], "height": size["height"]}, "device_scale_factor": 1}
                if args.state:
                    opts["storage_state"] = args.state
                ctx = browser.new_context(**opts)
                page = ctx.new_page()
                blocked = []
                guard_route(page, conf, blocked)
                item = {"page": pg["name"], "url": pg["url"], "size": size["name"],
                        "viewport": "%dx%d" % (size["width"], size["height"]), "key": key}
                base_path = os.path.join(base_dir, key + ".png")
                cur_path = os.path.join(cur_dir, key + ".png")
                try:
                    open_page(page, pg["url"], args.wait)
                    item["final_url"] = page.url
                    if blocked:
                        raise RuntimeError("the page tried to go to a site that is not allowed: %s" % blocked[0])
                    mask_locs, missing = [], []
                    for sel in masks:
                        loc = page.locator(sel)
                        (mask_locs if loc.count() else missing).append(loc if loc.count() else sel)
                    page.screenshot(path=cur_path, full_page=not args.viewport_only, animations="disabled",
                                    caret="hide", mask=mask_locs, mask_color="#8a8a8a")
                    item["current"] = cur_path
                    item["masked"] = [s for s in masks if s not in missing]
                    meta_path = base_path[:-4] + ".json"
                    if not os.path.isfile(base_path):
                        shutil.copyfile(cur_path, base_path)
                        with open(meta_path, "w") as f:
                            json.dump({"url": pg["url"], "masks": masks, "saved": datetime.datetime.now().isoformat(timespec="seconds"),
                                       "browser": args.browser}, f, indent=1)
                        item.update(status="New", baseline=base_path)
                        print("  New - saved as the baseline: %s" % base_path, flush=True)
                    else:
                        if os.path.isfile(meta_path):
                            with open(meta_path) as f:
                                old_masks = json.load(f).get("masks") or []
                            if sorted(old_masks) != sorted(masks):
                                item["mask_warning"] = "the baseline was saved with masks %s, this run uses %s - differences may only be the masks" % (old_masks or "none", masks or "none")
                                print("  WARNING: " + item["mask_warning"], flush=True)
                        diff_path = os.path.join(diff_dir, key + ".png")
                        c = compare(base_path, cur_path, diff_path, args.tolerance)
                        item.update(c, baseline=base_path)
                        if c["size_changed"]:
                            item["status"] = "Size changed"
                        elif c["changed_pixels"] > args.max_pixels and (not args.threshold or c["changed_pct"] > args.threshold):
                            item["status"] = "Changed"
                        else:
                            item["status"] = "Same"
                        if item["status"] == "Same" and not c["changed_pixels"]:
                            os.remove(diff_path)
                        else:
                            item["diff"] = diff_path
                        extra = (" (was %dx%d, now %dx%d)" % tuple(c["baseline_size"] + c["current_size"])) if c["size_changed"] else ""
                        print("  %s - %.3f %% of the page differs (%d pixels)%s" % (item["status"], c["changed_pct"], c["changed_pixels"], extra), flush=True)
                except Exception as e:
                    item["status"] = "Could not open"
                    item["error"] = str(e).splitlines()[0][:300]
                    print("  COULD NOT OPEN: " + item["error"], flush=True)
                ctx.close()
                results.append(item)
        version = browser.version
        browser.close()

    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    out = {"title": args.title, "started": datetime.datetime.now().isoformat(timespec="seconds"),
           "browser": "%s %s" % (args.browser, version), "signed_in": bool(args.state),
           "threshold_pct": args.threshold, "max_pixels": args.max_pixels, "tolerance": args.tolerance, "masks": masks,
           "sizes": sizes, "baseline_dir": base_dir, "counts": counts, "results": results}
    with open(os.path.join(args.out, "visual-results.json"), "w") as f:
        json.dump(out, f, indent=1)

    print("\nDone: " + ", ".join("%d %s" % (n, s) for s, n in sorted(counts.items())))
    print("Results: %s" % os.path.join(args.out, "visual-results.json"))
    sys.stdout.flush()
    subprocess.run([sys.executable, os.path.join(HERE, "visual_report.py"), "--out", args.out], check=False)


if __name__ == "__main__":
    main()
