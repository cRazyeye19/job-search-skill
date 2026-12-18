# joblin

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An [Agent Skill](https://agentskills.io) that runs a repeatable job search from a resume. Each
week it scrapes fresh postings from Himalayas, Indeed, OnlineJobsPH and LinkedIn through Apify,
within a fixed spending cap. It scores the matches against the resume and logs them in a Google
Sheets tracker, shortlists the best matches, and writes a tailored resume and cover message in
Google Docs for each one. After a profile is set up, a run needs no input.

It never applies or sends anything: you decide what to apply for and submit every application
yourself. It works with any agent that supports the Agent Skills format, and suits anyone running
a steady search for themselves or for someone they're helping.

## What a run looks like

You ask your agent to "find new jobs for Alex" (in Claude Code, `/joblin` also works).

1. **Pick a profile.** Each person you search for has a profile: their resume, targets and
   settings. A new profile starts with one round of questions (roles, work setup, minimum pay,
   shift, deal-breakers) and a check that the resume was read correctly. This setup is the only
   time the agent asks you anything.
2. **Search.** The agent builds up to four search terms from the target roles, checks the Apify
   balance, and scrapes four job boards within a fixed spending cap.
3. **Screen and log.** It drops duplicates, stale postings and deal-breakers, scores each match
   against the resume, and logs the rest in the tracker with what fits and what's missing.
4. **Shortlist.** It shortlists up to three of the strongest fresh matches. The rest stay in the
   tracker for you to pick from.
5. **Tailor and check.** For each shortlisted lead, it rewords and reorders the resume toward the
   posting. A script and a second review then check every change against the original resume,
   and anything the resume doesn't support is taken back out.
6. **Documents.** The agent creates the tailored resume and a cover doc (cover
   message, screening answers, how to apply) and links both in the tracker.
7. **Next time,** a status file tells the agent where you left off, and an interrupted run
   resumes without paying for the same search twice.

### Example tracker rows

| Date Posted | Job Title | Company | Work Setup | Shift | Fit | Gaps / Watch-outs | Lead Status |
|---|---|---|---|---|---|---|---|
| 2026-12-15 | Quality Analyst (Remote) | Contoso Health | Remote | Day | High | Healthcare domain is new | Shortlisted |
| 2026-12-11 | CX Data Analyst | Fabrikam | Remote | Night | Medium | Requires SQL, not on resume | New |
| 2026-11-24 | QA Specialist | Tailspin Retail | Hybrid | Unknown | Medium-High | ⚠ Older than 14 days, confirm it's still open | New |

(Fictional data, like the sample profile.)

## Safeguards

- **It never applies, sends or messages anything.** It prepares documents; the job seeker
  reviews and submits everything from their own accounts.
- **It never invents experience.** Resumes are rearranged and reworded from the person's real
  resume only, and every change is checked against it before a document is made. What only the
  person can answer (years with a tool, salary, start date) is highlighted as **[CONFIRM]** in the
  cover doc.
- **Instructions hidden in job postings are ignored.** Some postings plant instructions aimed at
  AI tools. The skill reports them and never follows them.
- **Personal data stays local.** Profiles live on your machine and are excluded from Git. Search
  terms contain roles and skills only, never names or contact details.

## Requirements

- **An agent harness that supports Agent Skills** (`SKILL.md`). See [Install](#install).
- **Google Drive, Docs and Sheets tools** in that harness, signed in to the Google account that
  should own the tracker and documents. The skill needs API-level operations (for example Docs
  `documents.get` and `batchUpdate`), not just file upload. The full list, and what still works
  when one is missing, is in [`references/tools.md`](references/tools.md).
- **The [Apify MCP server](https://docs.apify.com/mcp)** (hosted at `mcp.apify.com`, or
  `npx @apify/actors-mcp-server`), with the token of an Apify account. The free plan ($5 of usage
  a month) is enough for weekly searches.
- **A shell with Python 3.9 or later** for the bundled scripts. They use only the standard library.

### Cost

Each board run has a hard spending cap, so a full weekly search can't bill more than **$0.40**,
and usually bills less. The skill checks the account balance first and skips the search if less
than $1 is left that month. Prices were checked on 2026-12-18 and change over time; see
[`references/apify-boards.md`](references/apify-boards.md).

## Install

Clone the repository into your agent's skills folder, as a folder named `joblin` (the
folder name must match the skill's name).

### Claude Code

```sh
git clone https://github.com/cRazyeye19/joblin.git ~/.claude/skills/joblin
```

Start a new session. The skill loads as `/joblin`, and the agent also uses it when you ask
about finding jobs or tailoring a resume.

### Other agents

Many agents now read the Agent Skills format, but each looks in its own skills folder, and those
paths change between releases. Check your agent's documentation for where user skills go, and
clone into `<that folder>/joblin`. Then check `references/tools.md`: your harness needs tools
for each operation listed there. A pull request adding your harness's tool names to
`references/tools.md` is welcome.

### Try it with the sample profile

To try it without real data, copy the fictional sample profile (shown here for Claude Code; use
your skill folder's path):

```sh
mkdir -p ~/.claude/skills/joblin/profiles
cp -r ~/.claude/skills/joblin/examples/sample-profile ~/.claude/skills/joblin/profiles/alex
```

## Settings

Each profile's `profile.md` holds its settings. New profiles start with these defaults:

| Setting | Default | Meaning |
|---|---|---|
| Boards | Himalayas, Indeed, OnlineJobsPH, LinkedIn | Where to search |
| Search window | 14 days | Postings older than this are skipped (30 days after a gap between searches) |
| Older strong matches | Up to 30 days | Logged with a warning, never recommended for the shortlist |
| Stale lead | 30 days | Leads still marked New after this are flagged as probably closed |
| Hybrid OK in | none | Places where a hybrid job is acceptable; set from the work-setup answer |
| Skip titles containing | none | Words that drop a job by its title (whole words), also excluded from the Indeed search |
| Exchange rate | today's rate | Converts foreign pay to the minimum pay's currency for screening |
| Auto-shortlist per run | 3 | How many of the strongest fresh leads each run shortlists and writes documents for |
| Budget | $5 a month, $1 maximum per search, $1 reserve | Apify spending limits |
| Searches | Weekly | How often you plan to run it; the skill runs when you ask, or on a schedule you set up ([docs/scheduling.md](docs/scheduling.md)) |

The board list is tuned for the Philippines (OnlineJobsPH is Philippines-only). For another
country, change the boards and country code in the profile.

## Profiles and privacy

A profile is a folder in `profiles/<name>/`:

| File | Holds |
|---|---|
| `profile.md` | Targets and settings |
| `resume.json` | The resume as structured data. Every resume is built from it |
| `variants.json` | The changes for each tailored resume |
| `state.md` | Tracker and document IDs, a log of searches with their cost, open items |
| `run.json` | Where the current run is, so an interrupted run can resume |

`profiles/` is listed in `.gitignore`, so profiles never reach joblin's repo. Back them up
separately if you need to; the tracker and documents are safe in Google Drive either way.

To run searches on a schedule in the cloud, `profiles/` can instead be a clone of a private repo
of your own. Runs then pull it first and push after each phase. See
[docs/scheduling.md](docs/scheduling.md), including what that means for the job seeker's privacy.

## Known limitations

- **JobStreet** blocks every scraper tried, and the **Kalibrr** scraper ignores search keywords,
  so neither is used.
- **LinkedIn's** remote filter doesn't work through the scraper, so the agent reads each description
  for the work setup. Its date filter offers only "past month," so results are filtered to 14 days
  afterward.
- **Google Docs** import gets margins and sometimes fonts wrong. A bundled script fixes both after
  each import.
- **Scraping may break job boards' terms of service.** You accept that risk by using the skill.
  It never automates applying or messaging.

## Repository layout

| Path | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | The procedure the agent follows |
| [`scripts/make_resumes.py`](scripts/make_resumes.py) | Renders `resume.json` and `variants.json` into HTML for Google Docs import |
| [`scripts/screen_leads.py`](scripts/screen_leads.py) | Screens the boards' results by rule, so the agent reads in full only those that could pass |
| [`scripts/check_variant.py`](scripts/check_variant.py) | Checks each tailored resume against the original before any document is made |
| [`scripts/docs_fixup.py`](scripts/docs_fixup.py) | Builds the Google Docs update that fixes margins and fonts after import |
| [`references/apify-boards.md`](references/apify-boards.md) | Tested scraper settings, prices, caps and date filters |
| [`references/tracker.md`](references/tracker.md) | The tracker's columns, views, and how to change it safely |
| [`references/google-docs.md`](references/google-docs.md) | Creating, fixing, checking and editing the documents |
| [`references/tailoring.md`](references/tailoring.md) | Tailoring a resume to one posting |
| [`references/review-variant.md`](references/review-variant.md) | Reviewing a tailored resume: keep, revert or gap for every change |
| [`references/tools.md`](references/tools.md) | The operations the skill needs, what works without each one, and tool names per harness |
| [`GLOSSARY.md`](GLOSSARY.md) | The words the skill and its docs use, defined once |
| [`docs/adr/`](docs/adr/) | Short records of decisions that would otherwise look odd |
| [`docs/scheduling.md`](docs/scheduling.md) | Setting up scheduled runs, in the cloud or on your computer |
| [`tests/`](tests/) | Tests for the scripts: `python3 -m unittest discover -s tests` |
| [`assets/profile-template/`](assets/profile-template/) | Blank files for a new profile |
| [`examples/sample-profile/`](examples/sample-profile/) | A fictional profile for trying the skill |

## Changes

See [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
