# Step 3 - Collect evidence (only after the person approved the candidate list)

Goal: for every approved product, what does it do for each **part** in `brief.md` - with proof.

## 1. Pick the pages (2-3 per product)

From `candidates.md` plus a quick look for the other side of the flow - usually one page for the
**requester** (learner / user) and one for the **approver**, plus notifications if there is one.
Help-centre articles with screenshots and official product pages are best. Never more than 3 per product.

## 2. Capture them (one command, read-only)

```
python3 <plugin>/scripts/capture.py --out research/<feature-slug>/evidence \
    "TalentLMS=https://..." "TalentLMS=https://..." "LearnUpon=https://..." ...
```
It respects robots.txt, never clicks / types / submits (only page loads are allowed), leaves login
walls alone, waits 2 s between pages, and saves per product: `page-N.png`, `page-N.txt`, the page's
own screens `shot-N-M.png`, and `contact-sheet.png` (all screens as numbered thumbnails).
A page that could not be opened or was skipped is listed in `capture.json` - say so in the notes,
do not guess around it.

## 3. Read the evidence

For each product: read every `page-N.txt` completely, then look at `contact-sheet.png`, then open the
individual `shot-N-M.png` files that show a part of the flow (request form, waiting state, approver
list, messages). Never describe a screen you did not open.

## 4. Write `evidence/<product>/notes.md`

```
# <Product> - evidence            Checked: <date>   Sources: <links>
| Part (from brief.md) | What it does | Tag | Proof |
|---|---|---|---|
| 1. Starting the request | ... | Seen / From docs / Guessed / Not found | shot-1-3.png, page-1.txt "..." |
...
## Stands out (good)            - <pattern worth learning from, in our own words>
## Pain points                  - <what users / admins struggle with, with proof>
## Not covered by the evidence  - <parts we could not see - becomes an open question>
```
Tags: **Seen** = visible on a saved screen; **From docs** = stated in the text only; **Guessed** = logical
but not shown (say why); **Not found** = the evidence does not say. Quotes: short (a few words) and
only as proof. Describe screens in your own words.

## 5. Summary `evidence/README.md`

One table: product x part, each cell 3-8 words + tag letter (S / D / G / -), then a line per product
on evidence strength (how many parts Seen vs only From docs). Then stop and show it - the comparison
and recommendation (Steps 4-7) build on this table.
