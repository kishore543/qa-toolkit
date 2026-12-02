# feature-research

Ask one question about a feature: **how do other products do this, and what is the simplest version that
suits OUR customers?** The tool looks at free and public products that already have the feature, collects
proof from their public pages, compares how they do it, and recommends a design, with the questions for the
product owner and test ideas for QA.

`/brd` (a project skill) looks inward at our own recording. `/feature-research` looks outward (other products).

## Install

```
/plugin marketplace add kishore543/qa-toolkit
/plugin install feature-research@kishore-qa
```
Restart Claude Code, then install the two Python packages it uses (once per machine):
```
pip3 install -r ~/.claude/plugins/marketplaces/kishore-qa/plugins/feature-research/requirements.txt
python3 -m playwright install chromium
```
Already have qa-toolkit installed with its requirements? Then these are already there.
Update later with `/plugin marketplace update kishore-qa`.

## Use

```
/feature-research <the feature in plain words>
/feature-research course access request --for docs/BRD-Learner-Flows.md
/feature-research bulk user import --quick            (4 products instead of 8)
/feature-research certificates --include coursera.org --exclude example.com
```

## What happens - and where it stops for you

| Step | What it does | Saved in `research/` | Stops for you? |
|---|---|---|---|
| 0. Know the customer | First time only: drafts a customer profile from your BRD / docs, asks 5 short questions | `customer-profile.md` | Answer the questions |
| 1. Understand the feature | One-sentence feature, the parts to compare, what the BRD already says, its open points | `<feature>/brief.md` | Only if something is unclear (max 3 questions) |
| 2. Find products | Searches 3 groups: direct competitors, open / free products, the same pattern in well-known apps. Opens each page to confirm | `<feature>/candidates.md` | **Yes - approve the list** |
| 3. Collect evidence | Captures 2-3 public pages per product (read-only), reads every text and screen | `<feature>/evidence/` | Shows the summary |
| 4. Compare | Lists the patterns per part, scores each with a fixed rubric: Simple / Clear / Safe | `<feature>/comparison.md` | - |
| 5. Fit to our customers | Already have / Must have / Nice to have / Skip / Decision for the product owner, quoting the profile | `<feature>/fit.md` | **Yes - accept the Must list and decisions** |
| 6. Recommend | Simple flow, screen sketches, what changes vs today, Later, Not doing | `<feature>/report.md` | - |
| 7. Hand over to QA | Questions for the product owner, test ideas linked to BR / OP numbers, limits of the research | `report.md`, `report.html`, `sources.md` | Shows the report |

Every finding is tagged: **Seen** (on a saved screen), **From docs** (text only), **Guessed** (logical, not
shown), **Our rule** (no product shows it, our customer profile needs it).

Next step after the report: `/qa-toolkit:plan research/<feature>/report.md`, then `/qa-toolkit:cases`.

## Rules it follows

- **Public pages only.** It never creates accounts, starts trials or signs in unless you say yes for that
  product, and you type any password yourself. It never gets around a paywall, login or bot check.
- **Light on websites.** It reads at most 3 pages per product, respects robots.txt, waits 2 seconds between pages,
  and only loads pages. It never clicks, types or sends anything (`scripts/capture.py` blocks every request that isn't a page load).
- **Inspiration, not copying.** It recommends patterns in its own words, never another product's text, layout or branding.
- **Every claim has a source** and a date. `sources.md` lists every page captured.
- **Internal use only.** The evidence folder holds other products' screenshots and text, so don't republish it
  or put it in customer material.
- It never sends anything to anyone and never commits or pushes.

## Files

```
plugins/feature-research/
  .claude-plugin/plugin.json
  skills/feature-research/SKILL.md         the steps
  skills/feature-research/references/      one guide per step (customer-profile, evidence, compare, recommend)
  scripts/capture.py                       read-only page capture + contact sheets
  scripts/build_report.py                  report.md -> one offline report.html + sources.md
  templates/customer-profile.md            the profile layout
  requirements.txt
```
