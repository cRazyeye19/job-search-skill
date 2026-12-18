# The job tracker (Google Sheets)

One spreadsheet per profile, with two tabs. Its ID is in the profile's `state.md`. Tool names for
each operation are in `tools.md`; if your harness has a general Google Sheets guide or skill, read
it before the first Sheets write of a session. Sheets write tools often parse input like typing
in the Sheets UI, so check that dates and links landed as dates and links.

## Leads tab: every lead worth logging

| Col | Header | Values |
|---|---|---|
| A | Date Found | real date |
| B | Date Posted | real date, validated as a date. Convert "3 days ago" to a date when scraping. Unknown → leave blank and start Gaps / Watch-outs with "⚠ Date unknown" |
| C | Platform | Himalayas, Indeed, OnlineJobsPH, LinkedIn, or where it came from |
| D | Job Title | as posted |
| E | Company | as posted; "Not listed" if hidden |
| F | Job Link | full URL. This is the duplicate key: never log a link that's already here |
| G | Pay (as listed) | as written in the posting |
| H | Est. <currency> / month | converted estimate, e.g. "~78,000–87,000"; "Unknown – confirm ≥<minimum>" if not listed. Hourly: rate × hours per week × 52 ÷ 12, then convert at a current exchange rate |
| I | Work Setup | Remote / Hybrid / Onsite (dropdown) |
| J | Schedule (<local> time) | the hours converted to the job seeker's time zone |
| K | Shift | Day / Night / Mixed / Unknown (dropdown, colored) |
| L | Fit | High / Medium-High / Medium / Low (dropdown) |
| M | Why it fits | the posting's asks that the resume matches, in the posting's words; starts with "Auto-shortlisted: <fit>, posted <date>." when the run shortlisted it |
| N | Gaps / Watch-outs | missing requirements, red flags, application instructions. Starts with "⚠" when something must be confirmed before applying (an older posting, an unknown date, an unclear work setup); auto-shortlisting skips those leads |
| O | Resume Doc | `=HYPERLINK("<doc url>","Resume – <Company>")` |
| P | Lead Status | New / Shortlisted / Applied / Skipped / Closed (dropdown) |

A "Cover Doc" column belongs between Resume Doc and Lead Status. If the tab doesn't have it yet,
insert it there with `insertDimension` the first time a cover doc is created (see below).

**Saved filter views** (Data > Filter views), all sorted by Date Posted, newest first:
⭐ Top picks (Fit High or Medium-High, Lead Status not Applied/Skipped/Closed),
📋 To do (Lead Status not Applied/Skipped/Closed), 🆕 Fresh (posted in the last 14 days),
🏠 Remote only (Work Setup Remote), ☀️ Day shift only (Shift Day, still open).

**Conditional formats:** Date Posted is red and bold when older than 14 days
(`=AND(ISNUMBER(B2),TODAY()-B2>14)`); Shift is green for Day, purple for Night, orange for Mixed.

## Applications tab: one row per application the job seeker actually sent

Date Applied · Platform · Job Title · Company · Job Link · Work Setup · Salary · Fit Score ·
Resume Version · Status (Applied / Viewed / Interview / Offer / Rejected / Ghosted) ·
Follow-up Date · Notes

Only the job seeker applies. When they say they've applied: add the row here (Follow-up Date 7–10
days after Date Applied), and set the lead's Lead Status to Applied.

## Inserting columns safely

Filter views and the basic filter store column numbers. Insert a column with `insertDimension`
**inside** the filter range (before its last column), never append one after it: an insert inside
the range shifts every view's column numbers, an append leaves the new column outside all views.
After any insert, read `sheets.filterViews` back and check each view still filters the same
header (Lead Status was column 14 and became 15 after Resume Doc was inserted).

The Fresh view's 14 days can't use Sheets' built-in date options (they offer only past week,
month and year), so it uses a custom formula condition on Date Posted:
`{"condition": {"type": "CUSTOM_FORMULA", "values": [{"userEnteredValue": "=B2>=TODAY()-14"}]}}`.

## Creating a tracker for a new profile

Create the spreadsheet (Drive `files.create`, type `application/vnd.google-apps.spreadsheet`),
rename the first tab to Leads and add Applications, then in one Sheets
`spreadsheets.batchUpdate`: headers, frozen header row, the dropdowns above as
`setDataValidation`, date validation on the date columns, the conditional formats, the basic
filter over A1:P500, and the five filter views. Read it back and check every view before use.

## Staleness

On each run, mark leads that are still "New" and were posted more than 30 days ago: add
"⚠ Probably closed (30+ days)" to Gaps / Watch-outs. Don't change their Lead Status; the job
seeker decides. For Indeed links, the Indeed Actor's `jobKeys` lookup can confirm it (see
`apify-boards.md`); if it reports `expired`, set Lead Status to Closed and say so in the summary.
