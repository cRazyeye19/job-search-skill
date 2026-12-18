# Spec: screen_leads.py (joblin, Task 5)

Date: 2026-12-18
Status: built 2026-12-18 (`scripts/screen_leads.py`, `tests/test_screen_leads.py`). Settled in a design
interview; the "Decided while building" section records what changed after the first real run.

## Why

In the live test, LinkedIn returned 100 results. Reading every description through the agent
was too costly, so about 80 were treated as onsite unread, against the skill's own rule. Most of
screening is rule-based. A script does that part, and the agent reads in full only the results
that could pass.

## What the script decides

It **drops** a result only on a hard fact. When in doubt, it keeps it.

| Reason (output key) | Rule |
|---|---|
| `duplicate` | Its link is in the tracker, or appeared earlier in this run |
| `older_than_30_days` | Posted more than 30 days before `--today` |
| `pay_below_minimum` | Even the top of its pay range, converted to the minimum's currency per month, is below `--min-pay` |
| `onsite` | Stated outright as onsite (see Work setup), with no remote statement anywhere in the posting |
| `hybrid_elsewhere` | Stated outright as hybrid, and its location names none of the `--hybrid-ok` places |
| `skipped_title` | Its title contains a `--skip-titles` word as a whole word (plurals count, case ignored) |

It **marks** without dropping (marks travel to the agent and into Gaps / Watch-outs):
- `⚠ Older than 14 days – confirm it's still open`: posted 15 to 30 days ago (the window comes from `--window`).
- `⚠ Date unknown`: no posting date.
- `⚠ Work setup unclear – posting says both remote and onsite`: both kinds of statement present.
- `Names <tool>`: the description names a `--dont-claim` tool. The agent decides whether the
  posting requires it (a deal-breaker) or only prefers it.

Fit, deal-breakers and everything else stay with the agent.

### Pay

- Convert with `--rate CUR=N` (units of the minimum's currency per 1 CUR; the profile holds it,
  for example `USD=60`). A currency with no rate, or pay with no number, is kept.
- Per period, to a month: hour × hours per week (posting's value, else 40) × 52 ÷ 12;
  day × 5 × 52 ÷ 12; week × 52 ÷ 12; year ÷ 12. "task" pay is kept. This is the tracker's
  formula (`references/tracker.md`, column H).
- A range is compared by its top; a single value by itself.

### Work setup

Read from structured fields where a board has them, and from plain phrases in the description:
- Onsite: Himalayas `work_mode` "onsite"; Indeed location type onsite or "Work Location: In
  person"; phrases such as "Work setup: Onsite", "Fully onsite", "onsite only", "in-office".
- Hybrid: the same, with "hybrid".
- Remote: `work_mode` "remote", Indeed remote flags, or "remote", "work from home", "WFH",
  "work at home" in the title or description.
- Remote must be stated in the posting itself; a board's remote filter doesn't count (LinkedIn's
  does nothing).

## Input

```
python screen_leads.py --results BOARD=URL_OR_FILE [--results ...] --tracker-links FILE
    --today YYYY-MM-DD --window 14 --min-pay 50000 --rate USD=60 [--rate AUD=...]
    --hybrid-ok "Makati,Taguig" --skip-titles "software,engineer,tester"
    --dont-claim "Power BI,Tableau,SQL" --out FILE
```

- `BOARD` is `himalayas`, `linkedin`, `indeed` or `onlinejobsph`. A value starting with
  `https://` is downloaded (the run's signed results link works with no token); anything else is
  a saved JSON file of the run's items.
- `--tracker-links`: a text file, one tracker Job Link per line.
- `--today` makes date rules testable and exact.

Field mapping, from the boards' output on 2026-12-18:

| Field | Himalayas | LinkedIn | Indeed | OnlineJobsPH |
|---|---|---|---|---|
| link | `source_url` | `url` | `urls.indeed` | `url` |
| title | `title` | `title` | `title.text` | `title` |
| company | `company_name` | `companyName` | `company.name` | `companyName` |
| posted | `posted_at` | `postedDate` | `dates.posted` | `postedAt` |
| location | `location` | `location` | `location.formatted` | none (remote board) |
| setup | `work_mode` | none | `workArrangement.*` | none |
| pay | `salary_min/max`, `currency`, `salary_period` | `salary` (text) | `salary.min/max/currency/period` | `salaryMin/Max`, `salaryCurrency`, `salaryPeriod`, `hoursPerWeek` |
| description | `description` (HTML) | `description` | `description.text` | `description` |

## Output

- `--out FILE`: JSON `{"read": [...], "dropped": {...}, "total": N}`. Each `read` item has
  `board, link, title, company, posted, pay_text, pay_month_top, location, setup, marks,
  description` (HTML stripped). The agent reads every item in full.
- stdout: a short summary (counts read and dropped by reason), never descriptions, so it is
  cheap in the agent's context.

## Changes elsewhere

- **SKILL.md step 4.5**: run `screen_leads.py` with the profile's settings, then read in full
  every result in its `read` list; its marks start Gaps / Watch-outs. Done when every `read`
  item is either logged or dropped with a reason.
- **SKILL.md step 2 (new profile)**: "Hybrid OK in" comes from the work-setup answer; "Skip
  titles containing" starts empty with suggestions from the target roles; "Exchange rate" is
  today's rate for the minimum's currency.
- **Profile template, sample profile and local profiles**: three new settings rows, per person.
- **apify-boards.md**: the Indeed `-exclusions` are built from "Skip titles containing" instead
  of being edited per profile.
- **run.json**: each `apify_runs` entry also keeps its results link, so a resumed run can
  screen again without searching again (within the retention limit).
- **tools.md**: the script needs network access to download results; without it, save the items
  to files and pass the files.
- **README and CHANGELOG**.

## Tests (seam: the CLI, with files)

One small fictional results file per board, in its real field shape. No network.
- Each drop reason drops, and the counts report it.
- The keep-when-in-doubt cases: no date, unknown currency, task pay, remote-and-onsite, no setup.
- Marks: older than 14 days, date unknown, setup unclear, `Names <tool>`.
- Pay: hourly USD converted with the rate; a range reaching the minimum kept.
- Whole-word titles: "intern" drops "Marketing Intern" but keeps "Internal Quality Auditor";
  "tester" drops "Testers Needed".
- Same link twice in one run: one kept.

## Build order (tdd, one slice at a time)

1. Load and map one board (OnlineJobsPH, the flattest), output shape, duplicate rule.
2. Dates and marks. 3. Titles. 4. Pay. 5. Work setup. 6. The other three boards' mappings.
7. URL download (tested by hand once against a real run). 8. SKILL.md, profiles, references.

## Open for later

Matching the same job across boards (different links), and a per-board relevance score, are out
of scope.

## Decided while building

- **`--currency`**: the minimum pay's currency, so pay already in it needs no rate.
- **Pay periods**: Indeed writes "monthly" and "hourly"; both spellings are read.
- **Himalayas pay is never used**: its `salary_period` said "year" for a post that pays PHP 50,000
  a month, which would have dropped it. The agent reads the pay in the description.
- **Glued text**: LinkedIn strips line breaks ("Work setupFully onsite", "Work setup & shift:
  Onsite"), so setup phrases match without a leading word boundary and allow a few words before
  the colon.
- **`not_remote` (owner's decision)**: a result whose title and description never say remote, work
  from home or WFH, and whose location names a place beyond `--country` and outside
  `--hybrid-ok`, is dropped. On the first real run (136 results), stated-only rules left 97 to
  read; this rule left 28, and every lead logged by hand that day was still among them.
- **Remote with hybrid** is marked unclear and kept, like remote with onsite.
