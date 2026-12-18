# Changelog

Notable changes to this skill. Dates are when the change was committed.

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
