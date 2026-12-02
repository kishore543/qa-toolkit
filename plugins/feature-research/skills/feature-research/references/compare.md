# Steps 4-5 - Compare, then fit to our customers

Input: `brief.md` (parts, what we already have, open points), `evidence/README.md` + every
`evidence/<product>/notes.md`, and `research/customer-profile.md`.
We compare **patterns** (ways of doing a part), not products. Nobody wins "best product";
each part gets its best-fitting pattern.

## Step 4 - Compare (save `comparison.md`)

### 4.1 List the patterns per part
For each part in `brief.md`, write the different ways the products do it - one row per pattern,
in our own words ("pending status on the course card", not a product's wording). Add:
- **Who does it** - products, each with its tag letter (S = Seen, D = From docs).
- **Lurniq today** - what we do (BR number), or "not seen".
- A part where **no product** shows anything gets a row "Not found in any product" - do not invent one.

### 4.2 Score each pattern - same rubric every time (0-2 each, total out of 6)

| Score | **Simple** - for the person doing it | **Clear** - they know where they stand / what's next | **Safe** - keeps OUR rules (profile section 5) |
|---|---|---|---|
| 2 | nothing extra to do or fill in | status and next step obvious | helps a rule (e.g. records who / when / why) |
| 1 | one small extra step or field | partly clear | no effect on our rules |
| 0 | several extra steps / fields / waits | unclear or silent | works against a rule |

Not scored, shown next to the score:
- **Proof** - "S x2, D x1" (how many products, how strongly). A pattern seen in 1 product from docs
  only is weak - say so; never let a weak pattern beat a well-proven one on score alone.
- **Build size** - S / M / L, always **Guessed** (developers decide). Never use it to drop a Must.

Score Lurniq's current way with the same rubric so it can be compared fairly.

### 4.3 Odd one out
Where Lurniq does something **none or almost none** of the products do (or the opposite), list it
under "Lurniq is the odd one out" - it is either a strength to keep or friction to remove. Say which,
with the profile line that decides it.

## Step 5 - Fit to our customers (save `fit.md`)

Put every pattern in exactly one bucket:

| Bucket | Rule |
|---|---|
| **Already have** | Lurniq does it today (BR number). Note if evidence says ours could be clearer. |
| **Must have** | Answers an open point OR fixes a pain seen in the evidence, AND Safe >= 1, AND score >= 5 - or a profile rule requires it even if no product shows it (say "not from other products - from our rule ..."). |
| **Nice to have** | Helps, score >= 4, but not needed now - or it depends on a profile line still marked (To confirm). Say which line would turn it into a Must. |
| **Skip** | Safe = 0 (works against our rules), or score <= 3, or adds setup our customers do not need. Give the reason. |
| **Decision for the product owner** | The profile pulls both ways (e.g. simpler vs. more proof for audits). Give 2-3 options, our recommendation, and why. Never decide it silently. |

Every Must / Nice / Skip / Decision line has: the pattern, score, proof, **the profile line quoted**,
and the open point or BR it touches. End `fit.md` with a short table "Open points -> what the research
says" so the BRD owner can close them.

Then **stop and show** the Must list, the decisions and the Skip list. Step 6 (the recommended design)
builds only on what the person accepts here.
