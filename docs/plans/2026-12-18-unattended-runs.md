# Plan: unattended runs (joblin 0.4.0)

Date: 2026-12-18
Status: draft, awaiting the owner's review. Nothing is committed or pushed until the owner asks.

## Goal

After the first (setup) run, a joblin run needs no input: invoking it is enough. It searches,
shortlists, tailors, checks its own work and hands over documents, and an interrupted run picks
up where it stopped.

## Decisions this plan carries out

From the conversation on 2026-12-18 and the two research notes in `docs/research/`:

- **Search terms stay as they are:** at most 4, hard-coded in SKILL.md. No profile setting.
- **The resume-approval pause goes away.** A script check (`check_variant.py`) is the gate.
  A reviewer working from `references/review-variant.md` gives every changed field a verdict
  and settles it itself:

  | Reviewer finds | Verdict |
  |---|---|
  | Supported by `resume.json` | **keep** |
  | Overstates, or adds a tool, number or title | **revert** to the base wording |
  | The posting asks for something the resume is silent on | **gap**: take it out of the variant, add it to Gaps / Watch-outs and the cover doc |

  So resume docs carry no [CONFIRM]. [CONFIRM] lives only in the cover-and-answers doc, for
  facts only the job seeker knows (years with a tool, salary, start date).
- **Tailoring is not a separate skill.** It moves to `references/tailoring.md`, written as a
  self-contained task. Only `references/tools.md` says that Claude Code can run tailoring and
  review as subagents (fresh context); other harnesses run them inline.
- **Auto-shortlist** by rule; the cap per run is a profile setting.
- **Checkpoints:** a `run.json` in the profile, written after each phase; every phase is safe to
  rerun; a run with no request takes a **default action** instead of asking.
- **Resume layout:** the title/date tables become plain lines. Dates are validated. DOCX is
  offered through Google Docs' own download; no new export code.
- Setup (new profile) stays interactive. It is the one place questions are asked.

## Out of scope this iteration

Search-term changes, a plugin-marketplace install, an "ATS score", the live test (separate
go-ahead, Apify spend), and rebuilding the sibling's existing docs (they keep their tables).

## Test seams (confirm before the first test is written)

Tests use Python's standard `unittest`, in a new `tests/` folder, with fictional data only
(built from `examples/sample-profile/`). Run: `python3 -m unittest discover -s tests -v`.

| Seam | What it catches | What it misses |
|---|---|---|
| `check_variant.py` CLI: exit code and printed violations for a profile folder | Invented numbers, new capitalized names, skills not on the resume, unknown bullet ids, [CONFIRM] in a resume | A new lowercase tool ("sql") or a stretched duty in plain words: that's the reviewer's job |
| `make_resumes.py` CLI: the HTML it writes | Tables coming back; bad or missing dates stopping the build | How Drive's import renders the HTML (checked by the PDF export step) |

The SKILL.md and reference changes have no automated test; they're checked by the scenario
walk-through in Task 6.

---

## Task 1: `check_variant.py`, the gate

**Files:** create `scripts/check_variant.py`, `tests/test_check_variant.py`.

**Interface:** `python3 scripts/check_variant.py <profile_dir> [--only NAME ...]`
- Exit 0 and print `ok: <name>` per variant when clean.
- Exit 1 and print one line per violation, `<variant>: <field>: <problem>`, when not.
- Reuses `apply_variant()` from `make_resumes.py` (import it; don't copy it), so the existing
  bullet-id and bullet-order errors surface here too, as violations instead of `sys.exit`.
  This means `apply_variant` must raise an exception (new `VariantError(ValueError)`) that
  `make_resumes.main()` turns into `sys.exit`, keeping its current CLI behavior.

**Rules**, each a test written red first, one at a time:
1. `bullet_text` naming an unknown id → violation (existing check, now reported).
2. A number in a reworded bullet (digits, with `%`, `$`, `+`, `k` forms normalized) that isn't in
   that bullet's original text → violation. Numbers in `headline`/`summary` must appear somewhere
   in `resume.json`.
3. A capitalized term (a word starting uppercase that isn't the first word of a sentence or
   bullet, plus all-caps acronyms) in `headline`, `summary` or `bullet_text` that appears nowhere
   in `resume.json` (case-insensitive) → violation.
4. Each comma-separated item in `skills` / `skills_prepend` that appears nowhere in `resume.json`
   (case-insensitive) → violation.
5. `[CONFIRM]` anywhere in a variant → violation (resume docs carry none).
6. The sample profile's existing variant passes (guards against false positives on real
   rewording).

Done when all six tests are green and `check_variant.py examples/sample-profile` exits 0.

## Task 2: resume layout and dates in `make_resumes.py`

**Files:** modify `scripts/make_resumes.py`; create `tests/test_make_resumes.py`.

Tests, red first:
1. Building the sample profile writes HTML with no `<table`.
2. A role line reads `<b>Title</b> | 03/2022 - Present` on one paragraph (title bold, dates
   regular, joined by ` | `); an education line reads `Degree | Philippines • 2015 - 2019`.
3. A role whose `dates` lacks a start or an end (`"2022"`, `""`, `"03/2022 -"`) stops the build
   with a message naming the role.
4. Accepted date forms: `MM/YYYY`, `Mon YYYY` or `YYYY` (education only), then a hyphen or en
   dash, then the same forms or `Present`. Both existing resumes' formats (`03/2022 - Present`)
   pass unchanged; no reformatting.

Implementation: replace `two_col()` with a one-paragraph `title_line(left, right, bold=True)`;
add `check_dates(d)` called before rendering BASE. Leave `docs_fixup.py` alone: with no tables it
simply skips the width fix, and old docs that still have tables keep working.

Done when both test files are green and the sample BASE builds.

## Task 3: tailoring and review as reference files

**Files:** create `references/tailoring.md` and `references/review-variant.md`; modify SKILL.md
step 5 and `references/google-docs.md`.

Write both with `writing-for-agents`: steps with a checkable completion criterion, positive
wording, one source of truth per rule (the ground rules stay in SKILL.md and are pointed to, not
repeated).

- `tailoring.md`. Inputs: the posting, `resume.json`, `profile.md`. Output: one `variants.json`
  entry. Steps: list the posting's top asks; draft headline, summary, bullet order, single-bullet
  rewording, lead skills group; run `check_variant.py --only <Company>` until it exits 0.
  Done when the check exits 0.
- `review-variant.md`. Inputs: the posting, `resume.json`, the variant (not the drafter's
  reasoning). For each changed field, one verdict from the table above, with a one-line reason.
  Apply the verdicts to `variants.json`, list **gap** items for the cover doc, rerun the check.
  Done when every changed field has a verdict and the check exits 0.
- SKILL.md step 5 becomes: tailor (pointer) → review (pointer) → build, fix up, verify →
  cover doc → link → hand over. The pause in step 5.3 is removed.
- `google-docs.md`: the verify step checks the resume has no [CONFIRM]; the cover doc section
  says [CONFIRM] is for facts only the job seeker knows and lists the reviewer's **gap** items;
  the handover says to download as DOCX (File > Download) where a portal takes it, PDF otherwise.
  Remove "title/date table widths" wording that no longer applies to new docs.

Done when step 5 has no pause and both reference files exist with completion criteria.

## Task 4: auto-shortlist

**Files:** modify SKILL.md step 4.9–4.10, `assets/profile-template/profile.md`,
`examples/sample-profile/profile.md`, `references/tracker.md` (Why it fits), and each
local profile's `profiles/<name>/profile.md` (local only, never committed).

- New profile setting row: `Auto-shortlist per run | 3`.
- Rule: leads logged this run with Fit High or Medium-High, a known Date Posted inside the
  window, and no "⚠ Older than 14 days" or "Date unknown" note. Take High first, then
  Medium-High, newest first within each, up to the cap. Set them to Shortlisted and start Why it
  fits with `Auto-shortlisted: <fit>, posted <date>.` Everything else stays New; nothing is set to
  Skipped automatically.
- The report (step 4.9) says which were shortlisted and why, and which strong ones missed the cap.

Done when step 4 has no pause and the rule names every condition above.

## Task 5: checkpoints and the default action

**Files:** modify SKILL.md steps 1, 3 and 7; `assets/profile-template/` (add `run.json`
description to `state.md` header comment, no new file needed until a run writes one).

`profiles/<name>/run.json`, written after each phase, overwritten by the next run:

```json
{"date": "2026-12-18", "phase": "searched | logged | shortlisted | tailoring | done",
 "apify_runs": [{"board": "Himalayas", "runId": "...", "usageTotalUsd": 0.01}],
 "jobs": {"<Job Link>": {"resume_doc": "<id or null>", "cover_doc": "<id or null>"}}}
```

- **Step 1:** one profile → use it without asking. Several and none named → that's the only
  question a run may ask. Then read `run.json`: if its phase isn't `done`, resume from that phase.
  Past `searched`, read the recorded Apify runs' datasets instead of running the boards again.
- **Step 3 default action** (when the user named no task): finish an unfinished run; else search
  if the last search was 7 or more days ago; else tailor shortlisted jobs with no docs; else
  report status and stop. Always end with the report, never a question.
- **Idempotence:** before creating a doc, check `run.json` and the Leads row's Resume Doc and
  Cover Doc columns; reuse what exists.
- **Step 7:** `state.md` stays the human-readable log, written from `run.json` at the end; set the
  phase to `done` last.

Done when no step outside setup asks a question, and each phase names its checkpoint.

## Task 6: docs, harness notes, and a walk-through

**Files:** `references/tools.md`, `README.md`, `CHANGELOG.md` (0.4.0), SKILL.md ground rules.

- Ground rules: the [CONFIRM] sentence now says resume doubts are settled by the reviewer and
  [CONFIRM] is for the cover doc.
- `tools.md`: "Ask the user and wait" row → setup only. Claude Code notes: run tailoring and
  review as subagents (fresh context; the reviewer gets the inputs, not the drafter's reasoning).
  New "Running unattended" section: desktop/local scheduled tasks work, cloud ones start from a
  fresh clone and can't see `profiles/`. Cite `docs/research/skill-composition-and-autonomy.md`.
- README: "What a run looks like" (no stops after setup), Safeguards ([CONFIRM] wording),
  Settings table (auto-shortlist cap).
- Walk-through: read SKILL.md top to bottom as a fresh agent for three scenarios and note any
  step that would still stop or ask: (a) returning profile, no request, last search 8 days ago;
  (b) run interrupted after `logged`; (c) new profile. Fix what turns up.
- Run `python3 -m unittest discover -s tests -v` and the skill-creator validator
  (`scripts.quick_validate`) on the folder.
- Before any commit the owner asks for: `git status` shows nothing under `profiles/`, and a grep
  of tracked files finds no personal data.

Done when tests and the validator pass and the walk-through finds no stop outside setup.

## Review focus (risks no task's tests cover)

1. **The sibling's existing variants use `skills` full replacement.** They may fail rule 4.
   Expected: check only new variants (`--only`); report, don't rewrite, old ones.
2. **A posting asks for something the reviewer marks gap, but it's the posting's core
   requirement.** Expected: the lead still gets docs, and the gap is named at the top of the
   cover doc, not buried.
3. **Apify run recorded in `run.json` but its dataset expired** (unnamed storage retention).
   Expected: treat as not searched and run the boards again within the caps.
4. **Fewer qualifying leads than the cap, or none.** Expected: shortlist what qualifies, say so,
   and skip tailoring without error.
5. **Inline review in a harness without subagents** is the drafter grading itself. Expected:
   the script gate still runs; `tools.md` says the review is weaker there.

## Order and effort

Tasks 1–2 are code (TDD, about an hour together). Tasks 3–5 are SKILL.md and reference edits
and can be one sitting. Task 6 last. Each task ends in a working skill, so stopping between
tasks is safe.
