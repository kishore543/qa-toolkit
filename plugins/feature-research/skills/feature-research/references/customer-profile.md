# Step 0 - Know the customer (the customer profile)

The whole point of /feature-research is "what suits OUR customers", so every run starts here.

## Where the profile lives

`research/customer-profile.md` in the project root (one per product). Template:
`<plugin>/templates/customer-profile.md` (the plugin folder is two levels above this skill's folder).

## If the profile exists

1. Read it. If "Last reviewed" is more than 6 months old, say so in one line and carry on.
2. If the feature involves a role or rule the profile does not mention, ask ONE question about it
   and offer to add the answer to the profile (only add it after the person says yes).

## If the profile does not exist - build it (about 5 minutes, once)

1. **Draft first, ask second.** Read what the project already has - BRDs (`requirements/`, `docs/BRD-*.md`),
   test plans, README - and fill in what it states. Tag each drafted line with where it came from
   (e.g. "(BRD 5)"). Never guess silently: anything not stated stays empty or "(To confirm)".
2. **Ask the 5 questions**, showing your draft answer for each so the person only corrects it.
   Use the question tool with 2-4 likely answers + "Other" where possible; keep each question short.
   | # | Question | Fills |
   |---|---|---|
   | 1 | What kind of organisations buy the product, and why do they pick it over others? | Section 1 |
   | 2 | Who uses it, and how comfortable with technology is the main user? | Section 2 |
   | 3 | Which devices do they mostly use - work laptop, phone, both? | Section 3 |
   | 4 | Which languages and regions must it work for? | Section 4 |
   | 5 | Any rules it must follow, or things it must never do (compliance, approvals, privacy)? | Section 5 |
   Ask at most 4 in one go (tool limit); the 5th in a second round. Do not ask anything else.
3. **Write** `research/customer-profile.md` from the template with the confirmed answers, today's date in
   "Last reviewed", and "(To confirm)" on anything still open. Show it and ask: "Is this right?"
4. Save only after the person confirms (or apply their corrections first).

## Rules

- Facts only from the project's documents and the person's answers. No invented personas or numbers.
- No real names, emails, customer company names, passwords or prices in the profile - roles only.
- The profile is a shared team file: tell the person it can be committed so colleagues use the same one.
- Use the profile in later steps by quoting it ("profile: learners are low-tech, laptop at work") so
  every recommendation shows WHY it suits the customer.
