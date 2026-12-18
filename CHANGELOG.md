# Changelog

Notable changes to this skill. Dates are when the change was committed.

## 0.2.0 – 2026-12-18

Works with any agent harness that supports Agent Skills, not only Claude Code.

- Steps name the underlying Google and Apify API operations instead of Claude Code tool names.
- New `references/tools.md`: the operations the skill needs, what still works when one is
  missing, and per-harness tool names (Claude Code tested so far).
- `SKILL.md` declares `license` and `compatibility` in its frontmatter (Agent Skills spec).
- README: requirements and install for any agent, with Claude Code as the tested example.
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
