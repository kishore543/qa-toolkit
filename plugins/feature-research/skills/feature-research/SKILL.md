---
name: feature-research
description: Feature research across other products - for one feature, find free / public products that already have it, collect evidence from their public pages (screens, steps, help docs), compare them, and recommend the simplest design that suits OUR customers (from the project's customer profile), with sources, open questions and test ideas. Use when someone asks how other products / competitors do a feature, for competitor or UX research, "what is the best way to design X", feature benchmarking, or ideas to make a feature simpler.
---

# Feature research (product / UX)

One question: **how do other products do this feature, and what is the simplest version that suits
OUR customers?** It looks outward (other products); `/brd` looks inward (our own recording).

Paths: the plugin folder is two levels above this skill's folder.
- Customer profile template: `<plugin>/templates/customer-profile.md`
- Step guides: `references/` next to this file (read each one when you reach its step)
- Everything is saved in the project root under `research/` (profile) and `research/<feature-slug>/` (one run)

Input: `/feature-research <the feature in plain words>`, optionally `--for <BRD or notes file>`,
`--include <site>` / `--exclude <site>` (repeat), `--quick` (4 products instead of 8).

## Rules (all steps)

- **Public pages only.** Never create accounts, start trials or sign in unless the person says yes for
  that product; they type any password themselves. Never get around a paywall, login or bot check.
- **Light on websites:** a few pages per product; never bulk-download or crawl a whole site.
- **Inspiration, not copying:** recommend patterns ("a reason box under the request button"), never
  another product's exact text, layout, logo or branding. Short quotes only when needed as evidence.
- **Every claim has a source** (link + date checked). Tag each finding **Seen** (on a screenshot),
  **From docs** (help centre / official video) or **Guessed** (logical, not shown). Never present a
  guess as seen.
- **Our customers decide:** quote the customer profile when you say something suits or does not suit.
- Never send anything to anyone; never commit or push.

## Step 0 - Know the customer
Read `references/customer-profile.md` and follow it (build `research/customer-profile.md` the first time).

## Step 1 - Understand the feature

1. Write the feature as ONE sentence: **who** does **what**, and **what comes out of it**
   (e.g. "A learner asks to join a restricted course; an L&D admin approves or rejects; an approved
   learner is enrolled").
2. Find what we already know: search `requirements/`, `docs/`, `test-plans/` for the feature. If a BRD
   covers it, note its section and the open points about it - the research should help answer them.
3. List the **parts** of the feature to compare (usually 4-8), e.g. for an approval flow:
   where you start the request, what you must fill in, what you see while waiting, how the approver
   is told, how they decide (one / many at once), what the requester is told, what happens after.
4. Ask **up to 3 questions** only if the answer changes the research (e.g. "Can a learner cancel a
   request?" is NOT needed - that is a finding; "Is this for learners, admins or both?" might be).
   No questions needed -> say "No questions - starting the search" and go on.
5. Save `research/<feature-slug>/brief.md`: the sentence, the parts, what we already know (with BRD
   references), the profile lines that matter most for this feature, and the answers to any questions.

## Step 2 - Find products (the person approves the list)

1. **Search the web** (several searches in one go) for products that have the feature, in three groups:
   | Group | Why | How many (full / --quick) |
   |---|---|---|
   | **Direct** - products in our space (from the profile's "known products" and searches like "<product type> <feature>") | what our customers will compare us with | 4 / 2 |
   | **Open / free** - open-source or free products with a public demo or free plan | real screens we can look at without paying | 1-2 / 1 |
   | **Same pattern elsewhere** - well-known products where the same job is done well (e.g. "request access" in file sharing, joining a private group in chat tools) | simple, familiar patterns users already know | 2 / 1 |
   Add `--include` sites; drop `--exclude` sites. Never pick a product only because it is popular.
2. For each candidate, check (open the page - a search snippet is not evidence) that it **really has the
   feature** and **what public evidence exists**: help-centre article with screenshots, official demo
   video, public demo site, free plan, product tour. A candidate with no public evidence is dropped
   (say so) - we cannot compare what we cannot see.
3. Pick **8** (or **4** with `--quick`): mostly Direct, at least one Open / free and one Same pattern.
4. Save `research/<feature-slug>/candidates.md`:
   | # | Product | Group | Has the feature? | Public evidence we can use | Link(s) | Why picked |
   plus a short "Dropped" list (product - reason).
5. **Show the list and stop.** Ask the person to approve it, or add / remove products. Do not start
   Step 3 until they approve. Note any product where a free account would show much more - ask
   separately, product by product, and only if it matters.

## Step 3 - Collect evidence (only after the list is approved)
Read `references/evidence.md` and follow it: capture 2-3 public pages per product with
`<plugin>/scripts/capture.py`, read every text and the screens that matter, write
`evidence/<product>/notes.md` per product and the summary `evidence/README.md`, then show the summary.

## Steps 4-5 - Compare, then fit to our customers (the person reviews)
Read `references/compare.md` and follow it: list the patterns per part, score each one with the fixed
rubric (Simple / Clear / Safe, 0-2 each) and show its proof, save `comparison.md`; then put every pattern
in Already have / Must have / Nice to have / Skip / Decision for the product owner, quoting the profile,
save `fit.md`, and **stop** - show the Must list, the decisions and the Skip list for review.

## Steps 6-7 - Recommend a simple design, hand over to QA (only after Step 5 is accepted)
Read `references/recommend.md` and follow it: write `report.md` - the flow, screen sketches, what changes
vs today, Later / Not doing, questions for the product owner, test ideas and the limits of the research -
then build `report.html` and `sources.md` with `<plugin>/scripts/build_report.py research/<feature-slug>`.
Open the HTML and look at it, then tell the person: the design in 3-5 lines, the questions for the product
owner, and the next command (`/qa-toolkit:plan research/<feature-slug>/report.md`).
