# Plan: fixes from the 0.4.0 live test

Date: 2026-12-18
Status: draft, awaiting the owner's review. Nothing is committed or pushed until the owner asks.

## Background

The first unattended run (2026-12-18) worked end to end without a question, for 0.066 USD.
It also turned up the problems below. The `$1`/`$5` placeholder bug in SKILL.md is already
fixed (amounts now read "1 USD", with `tests/test_skill_md.py` guarding it).

## Out of scope this iteration

The Runs tab / report destination, the "why skipped" feedback loop and scheduling (ideas #2, #5,
#6 from the ask-matt review); evals.

## Test seams (confirm before the first test is written)

| Seam | What it catches | What it misses |
|---|---|---|
| `check_variant.py` CLI with a new `--posting <file>` | Words a tailored resume borrows from the posting that the resume never uses | Stretches in words the posting doesn't use |
| `make_resumes.py` CLI (HTML out) | Duplicate skills after a prepended group | Anything about Docs import |
| `docs_fixup.py` CLI (JSON out) | A batch that sets the same style on adjacent runs separately | Whether Docs accepts it (checked on the next real import) |

---

## Task 1: settle "posting echoes" in the script, not by the reviewer

**Problem:** both tailoring agents added "recurring" to the RCA bullet. One reviewer reverted
it and the other kept it: the same wording got opposite verdicts. The words in question come
from the posting ("recurring quality concerns", "recurring errors").

**Fix:** `check_variant.py <profile_dir> --only NAME --posting <file>`. A word of 4+ letters in
a changed field (headline, summary, `bullet_text`, skill items) is a violation when it appears
in the posting and nowhere in `resume.json` (plurals count, common words skipped).

Tested on today's two variants before planning: it flags exactly "recurring" and "interactions"
in one of them, the two words its reviewer called closest calls, plus "that"
(fixed by the common-word list). Nothing in the other after its review.

Tests, red first: an echoed posting word is a violation; the same word without `--posting`
passes; a word on the resume that the posting also uses passes; common words pass.
`tailoring.md` and `review-variant.md` pass `--posting` in their check step.

## Task 2: close the auto-shortlist gap

**Problem:** a test lead was shortlisted although its posting says both "Remote" and
"Fully onsite". The rule only excluded the "older than 14 days" and "date unknown" notes.

**Fix (SKILL.md step 4.7 and 4.9, tracker.md):** screening starts a Gaps / Watch-outs note
with "⚠" for anything to confirm before applying (an unclear work setup or location, an
older posting, a date unknown, a likely-closed listing). Auto-shortlist skips every lead with
a "⚠" note. One marker, one rule, instead of a growing list of phrases.

## Task 3: drop duplicate skills after a prepended group

**Problem:** a tailored resume's new first skills group repeats items that appear again in
the base groups below it (seen in both resumes).

**Fix (`make_resumes.py` `apply_variant`):** after prepending, remove from the later groups any
item that the prepended group already lists (case-insensitive); drop a group left empty.
Tests: no item appears twice; base resumes are unchanged; the sample variant still builds.

## Task 4: smaller fix-up batches

**Problem:** an Arial import produced a 90-request batch, one per text run.

**Fix (`docs_fixup.py`):** merge adjacent runs that get the same font and bold into one range
(done by hand in the live test: 90 → 75 requests, applied cleanly).
Tests: two adjacent runs with the same bold become one request; a bold change splits them.

## Task 5: screening at scale (design first)

**Problem:** with 100 LinkedIn results, reading every description was too costly, so ~80
results listed under a non-Cebu city were treated as onsite unread. The skill says to read
every description.

**Proposal:** `scripts/screen_leads.py` takes the boards' raw results plus the tracker's links
and profile settings, and does the rule-based part: duplicates, dates and window, pay floor,
and a location pre-filter that only drops a result when its text says onsite or in-office
outright. It returns the shortlist of results the agent must read in full. This is the
"screening script" idea from the ask-matt review; it has open design questions (each board's
fields differ), so it goes through `/grill-with-docs` before any code.

## Task 6: notes in references (no code)

- `apify-boards.md`: OnlineJobsPH's 0 results came from the terms, not from its only-new mode
  (that mode is off by default; its status line is misleading). Say how to read `RUN-SUMMARY`,
  and that a 0 from it is normal. (Corrected when Task 6 was done: the first reading was wrong.)
- `apify-boards.md`: unnamed datasets are kept 7 days (account `dataRetentionDays`), which
  bounds how late an interrupted run can resume from `run.json`.
- CHANGELOG: 0.4.1 entry for the placeholder fix and Tasks 1–4 and 6.

## Order

Tasks 1 and 2 first (they decide what gets shortlisted and what a resume may say), then 3, 4
and 6. Task 5 waits for its design session.
