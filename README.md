# job-search: a Claude Code skill

Runs a repeatable job search for one person at a time from their resume:

1. Scrapes fresh postings from Himalayas, Indeed, OnlineJobsPH and LinkedIn with Apify Actors,
   within a per-search spending cap.
2. Screens and scores them against the resume, and logs matches in a Google Sheets tracker.
3. Builds tailored resumes and cover-and-answers documents in Google Docs for the jobs the user
   shortlists.

It never applies or sends anything: the job seeker reviews and submits every application.

## Install

Clone into your Claude Code skills folder, so the skill loads as `/job-search`:

```sh
git clone https://github.com/cRazyeye19/job-search-skill.git ~/.claude/skills/job-search
```

It needs these connectors in Claude Code: Google Sheets, Google Docs and Google Drive (claude.ai
connectors), and the Apify MCP server with the token of the Apify account to bill. Python 3.9+
runs the scripts; they use only the standard library.

## Layout

| Path | What it is |
|---|---|
| `SKILL.md` | The procedure Claude follows: start, new profile, search, tailor, log, finish |
| `scripts/make_resumes.py` | Renders a profile's `resume.json` and `variants.json` into HTML for Google Docs import |
| `scripts/docs_fixup.py` | Builds the Docs API batch that fixes margins, table widths and fonts after import |
| `references/apify-boards.md` | Tested Actor inputs, prices, spending caps, date filters, boards to avoid |
| `references/tracker.md` | The tracker's columns, filter views, and how to change it safely |
| `references/google-docs.md` | Creating, fixing, verifying and editing the resume and cover docs |
| `assets/profile-template/` | Starting files for a new person's profile |

## Profiles are not in this repository

Each person's data lives in `profiles/<name>/` (`profile.md`, `resume.json`, `variants.json`,
`state.md`). It holds resumes and contact details, so `.gitignore` keeps the whole folder out of
Git. Back it up separately if you need to.
