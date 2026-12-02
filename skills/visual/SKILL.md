---
name: visual
description: Visual regression testing - take screenshots of key pages at desktop and phone size, compare them pixel by pixel with saved baseline pictures, mark every change in red, and build a plain-language report (before / now / difference, a wipe slider, where the change is). Read-only. Changes are only accepted as the new baseline when a person approves them. Use when someone asks for visual testing, visual regression, screenshot comparison, "did the layout / design / UI change", pixel diff, or checking a release did not break how pages look.
---

# Visual regression check (QA engineer style)

One question: **does any page LOOK different from the saved "how it should look" picture?**
It catches what functional tests miss - a moved or hidden button, overlapping text, a missing
logo, a wrong colour, a changed price, a page that scrolls sideways on a phone.

Paths: the toolkit folder is two levels above this skill's folder.
- Check (builds the report at the end): `<toolkit>/scripts/visual_check.py`
- Report only: `<toolkit>/scripts/visual_report.py --out reports/visual`
- Practice site with 8 switchable changes: `<toolkit>/demo/visual_demo_app.py` (http://localhost:8810, control page `/_demo`)

How it works:
1. **First run** - no baseline yet: each screenshot is saved in `visual/baseline/<browser>/<page>-<size>.png` ("New").
2. **Later runs** - a new screenshot is compared with the baseline: **Same**, **Changed**, **Size changed**
   or **Could not open**. Same means not one pixel differs beyond tiny colour noise (`--max-pixels 0`).
3. **A person decides** about each change: meant -> `--approve` (it becomes the new baseline);
   not meant -> it is a visual bug (`/qa-toolkit:bug`).

## Rules

- **Never approve a change yourself.** `--approve` only after the PERSON has looked at the report and
  said, for that screenshot, that the change was meant. Show them the card first; ask with the
  screenshot name. "Approve all" is not something you offer. Ask for a short reason (ticket, release
  note) and pass it with `--reason` - it goes into `visual/baseline/approvals.log`.
- **Never delete or overwrite baselines** to make a run pass, and never raise `--max-pixels` /
  `--threshold` to hide a change you found. Only raise them when an UNCHANGED page keeps showing a
  few changed pixels, say so, and say what number you used.
- **Only sites in `qa-toolkit.yaml` `allowed_hosts`.** The check is read-only: it opens pages and
  scrolls; it never clicks, types or submits. Safe on QA like the normal tests.
- **Sign-in is saved, never typed by you.** Pages behind a login need `--state <file>`; make one with
  `visual_check.py --save-state .auth/state.json <login URL>` (a window opens, the PERSON signs in and
  presses Enter). The file holds a session cookie: `.auth/` goes in `.gitignore`.
- **Page names are the baseline file names.** Keep `Name=URL` exactly the same between runs, or the
  page looks "New" again.
- **Same browser, same kind of computer as the baseline.** Fonts draw slightly differently on another
  OS. Baselines made on a Mac are for Mac runs; CI on Linux needs its own baselines.
- Baselines (`visual/baseline/` with the `.json` files and `approvals.log`) belong in git, so the whole
  team compares against the same pictures. `reports/visual/` does not.
- Nothing is committed or pushed by you.

## Steps

1. **Check the setup.** `qa-toolkit.yaml` with the site in `allowed_hosts`; Python with
   `playwright pyyaml pillow` (the project's virtual environment is fine).

2. **Pick the pages.** Ask which pages, if not said: the main pages of each role and key forms, each
   with a short stable name: `"Dashboard=https://qa.example.com/home"`. Only what is on screen when the
   page loads is compared - for a dialog or a later step, add a page entry that opens it directly, or
   say it is not covered.

3. **Find the parts that change on every visit, BEFORE the first baseline.** Open each page twice
   (or run the check twice) and look for: clocks, dates, "x minutes ago", avatars, random tips or
   banners, ads, carousels, charts with live data, counters. Mask each with a CSS selector:
   `--mask ".clock" --mask "img.avatar"`, or once for the project in `qa-toolkit.yaml`:
   ```yaml
   visual:
     mask:
       - ".clock"
       - "img.avatar"
   ```
   Two traps (both seen on the practice site):
   - **A mask hides a part but does not stop it moving the page.** A tip whose text length changes
     can wrap to 2 lines and push everything below it down -> false "Changed". Mask the part's whole
     fixed-size container instead, or tell the developers it has no fixed size.
   - **A masked part that changes WIDTH** (e.g. a time that gains "AM" a second after loading) makes
     the grey box a different size -> a few changed pixels at its edge. Mask its container.
   Keep the mask list the same between runs; the check warns if it differs from the baseline's.

4. **First run = baselines.** From the project root:
   ```
   python3 <toolkit>/scripts/visual_check.py --title "<Product> - <role>" --mask ".clock" \
       "Login=https://qa.example.com/login" "Signup=https://qa.example.com/signup"
   python3 <toolkit>/scripts/visual_check.py --title "<Product> - <role> (signed in)" --state .auth/state.json \
       "Dashboard=https://qa.example.com/home" "Settings=https://qa.example.com/settings"
   ```
   Then **look at the baselines yourself** (`reports/visual/visual-report.html` thumbnails, or the PNGs):
   a baseline must show the page correctly - not a spinner, an error, a cookie banner or the login page.
   A wrong baseline makes every later run wrong. Then run once more with nothing changed: it must say
   **NO CHANGES**. If an unchanged page shows changed pixels, find the moving part (step 3) first.
   Options: `--sizes desktop=1280x800,phone=390x844` (default), `--browser firefox|webkit`,
   `--wait 2000` (slow pages), `--viewport-only`, `--max-pixels N`, `--out <folder>`.
   About 5-10 seconds per page and size.

5. **After a change / before a release:** run the same command again (same names, masks, sizes).

6. **Explain the result.** `open reports/visual/visual-report.html`. Say the verdict, then for each
   Changed / Size changed screenshot: what changed in plain words (look at the before / now /
   difference pictures - "the Save button moved below the form", "the price lost its decimal point"),
   where, and whether it looks meant (matches a ticket / release note) or like a bug. Pages that could
   not open: why.

7. **The person decides, screenshot by screenshot:**
   - meant -> `python3 <toolkit>/scripts/visual_check.py --approve <name> [<name> ...] --reason "<why>"`
     (`<name>` as in the report, e.g. `dashboard-phone`; a page name like `dashboard` = all its sizes).
     The old baseline is kept in `reports/visual/replaced/`; the report is rebuilt with "Approved".
   - not meant -> a visual bug: `/qa-toolkit:bug` (attach the difference picture), or tell the developers.
   Remind them to commit `visual/baseline/` (pictures, `.json`, `approvals.log`) after approving.

## Reading the verdict

| Verdict | Meaning |
|---|---|
| NO CHANGES | Every compared page matches its baseline (new baselines may also have been saved) |
| CHANGES TO REVIEW | At least one screenshot looks different - a person must look at each one |
| ALL CHANGES APPROVED | Every change was looked at and accepted; the rest are the same |
| BASELINE SAVED | First run - nothing to compare yet; run again later |
| COULD NOT CHECK EVERYTHING | Some pages did not open; nothing else changed |

## Statuses

- **Same** - not one pixel differs (beyond `--max-pixels`, default 0).
- **Changed** - pixels differ; the difference picture tints them red and outlines the changed area.
- **Size changed** - the page got taller, shorter or wider (wider on a phone = it scrolls sideways - usually a bug).
- **New** - no baseline existed; this screenshot became the baseline. Check it is correct.
- **Approved** - a person accepted the change; it is now the baseline.
- **Could not open** - the page did not load (address, site down, sign-in expired).

## Practice first

```
python3 <toolkit>/demo/visual_demo_app.py            # http://localhost:8810, add localhost to allowed_hosts
python3 <toolkit>/scripts/visual_check.py --mask ".clock" --mask ".tip" \
    "Home=http://localhost:8810/" "Courses=http://localhost:8810/courses" "Profile=http://localhost:8810/profile"
```
Run it twice (BASELINE SAVED, then NO CHANGES), then switch a change on at
http://localhost:8810/_demo (button-moved, button-colour, price, logo-missing, overlap, banner,
phone-overflow, text-size), run again and find it in the report. Each one should be caught before
you trust a clean result on a real site.
