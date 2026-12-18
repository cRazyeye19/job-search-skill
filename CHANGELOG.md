# Changelog

Notable changes to this skill. Dates are when the change was committed.

## 0.6.0 – 2026-12-18

**Scheduled runs.** New `docs/scheduling.md` sets up runs on a schedule: a cloud scheduled task
(runs with the computer off), a desktop app task, or cron.

- The profiles folder can be a clone of a private git repo, or another folder the task prompt
  names. When it is a git repo, a run pulls first, commits and pushes after each checkpoint, and
  stops with a report when a push is rejected. Local profiles work as before.
- `references/tools.md`, "Running unattended", now covers cloud runs.
- New `GLOSSARY.md` and `docs/adr/` (five decision records). The skill's files now say cover doc,
  tailored resume, shortlisted lead and board run where they used other words.

## 0.5.0 – 2026-12-18

**Screening by script.** New `scripts/screen_leads.py` reads each board's results straight from
the run's results link and drops what rules settle: duplicates, postings over 30 days old, pay
below the minimum, stated onsite, hybrid outside the allowed places, skipped title words, and
postings that never say remote while naming an office city. It keeps anything in doubt and marks
it. The agent then reads in full only what's left (on the first real run: 28 of 136).

- Three new per-profile settings: "Hybrid OK in", "Skip titles containing" and "Exchange rate".
  Add them to existing profiles' `profile.md`; new-profile setup asks for them.
- The Indeed search's `-exclusions` come from "Skip titles containing".
- `run.json` keeps each run's results link, so a resumed run screens again without searching.

## 0.4.3 – 2026-12-18

Notes in `references/apify-boards.md`, no behavior change:
- Read a run's cost from its run record; `get-actor-run` leaves `usageTotalUsd` out.
- A run's results last the account's data retention (7 days on the free plan), which limits how
  late an interrupted run can reuse them.
- OnlineJobsPH: leave only-new mode off; an empty result usually means the terms found few
  listings there, and `RUN-SUMMARY` shows why.

## 0.4.2 – 2026-12-18

- **No repeated skills in a tailored resume.** When a variant adds a skills group at the top,
  `make_resumes.py` removes those items from the groups below it and drops a group left empty.
  Base resumes are unchanged.
- **Smaller font fix-up batches.** `docs_fixup.py` merges neighboring text runs that get the same
  font and bold into one request (90 requests became 75 on a real resume).

## 0.4.1 – 2026-12-18

Fixes from the first unattended run.

- **Amounts in SKILL.md read "1 USD", not "$1".** Claude Code replaces `$0`, `$1`, … in a
  skill with the words it was invoked with, so "$1 maximum per search" loaded as "test maximum
  per search". A test now keeps `$<number>` out of SKILL.md.
- **`check_variant.py --posting <file>`** flags words a tailored resume borrows from the posting
  that the resume never uses (for example "recurring" failure points). Two reviewers had given
  the same borrowed word opposite verdicts; the script now settles it the same way every time.
  Tailoring and review pass the posting.
- **Auto-shortlisting skips any lead whose Gaps / Watch-outs starts with "⚠"**, the mark for
  anything to confirm before applying: an older posting, an unknown date, or a work setup the
  posting leaves unclear or contradicts.

## 0.4.0 – 2026-12-18

Runs without input after a profile is set up.

- **Shortlisting is automatic.** Each run shortlists up to "Auto-shortlist per run" leads
  (default 3): High, then Medium-High fits with a posting date inside the search window. Other
  leads stay New. Add the setting to existing profiles' `profile.md`.
- **Resume changes are checked instead of approved.** New `scripts/check_variant.py` rejects a
  tailored resume that adds a number, a name, a skill word or a [CONFIRM] the original doesn't
  have. A review (`references/review-variant.md`) then keeps, reverts or moves to the cover doc
  every change. Tailoring itself moved to `references/tailoring.md`.
- **[CONFIRM] appears only in the cover-and-answers doc**, for what only the job seeker knows.
- **Interrupted runs resume.** Each profile keeps a `run.json` checkpoint; a resumed run reuses
  the Apify results it already paid for and never creates a doc twice.
- **A run with no request takes a default action** (search if 7+ days since the last search,
  then tailor) instead of asking.
- **Resume layout:** titles and dates are one plain line (`Title | 03/2022 - Present`) instead
  of a two-cell table, since ATS vendors advise against tables. A role's dates must have a start
  and an end, or the build stops. Existing docs keep their old layout until rebuilt.
- Handover suggests downloading the resume as DOCX for portals that take it.
- New `tests/` for the scripts.

## 0.3.0 – 2026-12-18

Renamed from job-search to **joblin**.

- The skill's `name`, its folder and its command are now `joblin` (`/joblin` in Claude Code).
- The repository moved from `cRazyeye19/job-search-skill` to `cRazyeye19/joblin`; GitHub
  redirects the old address.
- To update an existing install, rename the skill folder from `job-search` to `joblin`. Profiles
  inside it move with it.

## 0.2.0 – 2026-12-18

Works with any agent harness that supports Agent Skills, not only Claude Code.

- Steps name the underlying Google and Apify API operations instead of Claude Code tool names.
- New `references/tools.md`: the operations the skill needs, what still works when one is
  missing, and per-harness tool names.
- `SKILL.md` declares `license` and `compatibility` in its frontmatter (Agent Skills spec).
- README: requirements and install for any agent, with Claude Code as an example.
- Script descriptions refer to the Docs API (`documents.get`, `documents.batchUpdate`); the
  scripts' behavior is unchanged.

## 0.1.0 – 2026-12-18

First version.

- Runs a job search from a person's profile: Apify search across Himalayas, Indeed, OnlineJobsPH
  and LinkedIn with per-board spending caps; screening and scoring against the resume; logging in
  a Google Sheets tracker; tailored resumes and cover-and-answers docs in Google Docs.
- Stops for the user twice: choosing the shortlist, and approving each job's resume changes.
- Defaults: 14-day search window, older strong matches flagged up to 30 days, leads stale after
  30 days, $1 maximum per search with a $1 reserve.
- `make_resumes.py` and `docs_fixup.py` scripts, reference notes, a profile template and a
  fictional sample profile.
