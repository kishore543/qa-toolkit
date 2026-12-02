# Steps 6-7 - Recommend a simple design, hand over to QA

Input: `fit.md` **as the person accepted it** (Must list, their answer to each decision), `comparison.md`,
`brief.md`, the profile. Build only on accepted items. Nice to have goes under "Later", Skip under "Not doing".

## Step 6 - The recommended design (in `report.md`)

### 6.1 Design rules (check the design against each one before writing it down)
1. **Fewest steps** - count the clicks / fields for each role; never add one that no Must needs.
2. **One place for status** - the person sees where they stand where they already look (the card, the list),
   not on a separate page.
3. **Every screen says what happens next** - after any action, one plain sentence.
4. **Nothing silent** - every request and decision tells the other person by default (no admin setup needed).
5. **Our rules stay intact** - every profile rule in section 5 (records, who decides, sign-in) is kept; say how.
6. **Patterns, not copies** - our own wording and layout; never another product's text, layout or branding.

### 6.2 Write it as
- **The flow** - a ```flow block, one step per line: `Role | what happens`. Use the real role names from the
  profile. Branches as separate lines starting with `Role | If ... :`.
- **Screen sketches** - one ```sketch block per screen that changes (plain-text wireframe: `[ Button ]`,
  `( status pill )`, `[____ text box ____]`). Only screens that change; label each "Today -> Recommended" if useful.
- **What changes vs today** - table `Part | Today (BR) | Recommended | Why (profile / evidence) | Closes`.
- **Later** (accepted Nice to have, with the trigger that would bring them in) and **Not doing** (Skip, one line why).
- Tag claims in text with `[Seen]`, `[From docs]`, `[Guessed]` or `[Our rule]` (no product shows it, our profile needs it).

## Step 7 - Hand over to QA (also in `report.md`)

- **Questions for the product owner** - every decision still open, every (To confirm) profile line that
  changes the design. `# | Question | Why it matters | Blocks`.
- **Test ideas** - one line each, linked to the change it checks (M1, D1...) and the BR / OP it touches.
  Cover: happy path per role, each error / limit, each state change (waiting -> approved / rejected / cancelled),
  records (who / when / why), permissions (a learner cannot approve), and both devices from the profile.
  These are ideas, not test cases - say "`/qa-toolkit:plan research/<feature>/report.md` then `/qa-toolkit:cases`
  turns them into a plan and cases".
- **Limits of this research** - evidence that was text-only, parts no product showed, products dropped.

## Build the report

```
python3 <plugin>/scripts/build_report.py research/<feature-slug>
```
It writes `sources.md` (every page captured, from `evidence/capture.json`, with date and status) and
`report.html` - one file, opens offline, with the report, the comparison and fit linked, and the sources.
Open the HTML and look at it before telling the person it is done. Never send or publish it; it contains
other products' material for internal use only.
