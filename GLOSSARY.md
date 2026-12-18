# Joblin

A repeatable job search for one person at a time: find postings, track them, and prepare tailored
documents that the job seeker reviews and sends themselves.

## People

**Job seeker**:
The person whose job search it is. Only they apply, send or message anyone.
_Avoid_: user, candidate, applicant

**Operator**:
The person who runs joblin for a job seeker. They may be the job seeker or someone helping them.
_Avoid_: user, owner

## Profile and tracker

**Profile**:
Everything joblin knows about one job seeker: targets, settings, the resume, and the record of past runs.
_Avoid_: account, user data

**Tracker**:
The job seeker's spreadsheet of leads and applications, one per profile.
_Avoid_: job sheet, log

**Application**:
A lead the job seeker has applied to themselves, recorded with a follow-up date.
_Avoid_: submission

## Finding leads

**Run**:
One invocation of joblin for one profile, from start to its final status report.
_Avoid_: session, job

**Search**:
The part of a run that scrapes the job boards for new postings.
_Avoid_: scrape, crawl

**Board**:
A job site joblin searches.
_Avoid_: platform, source, site

**Board run**:
One scraper job against one board during a search.
_Avoid_: run, actor run

**Search terms**:
The few role and skill phrases a search sends to every board.
_Avoid_: keywords, queries

**Search window**:
How far back a search looks for postings: normally 14 days, longer after a gap between searches.
_Avoid_: date range

**Posting**:
An employer's job ad, as published on a board.
_Avoid_: job, listing, ad

**Result**:
One posting as a board run returns it, before screening.
_Avoid_: job, hit

**Screening**:
Dropping results that break a hard rule and keeping everything in doubt for a full read.
_Avoid_: filtering

**Lead**:
A result that survived screening and reading and is logged in the tracker.
_Avoid_: job, opportunity, match

**Fit**:
How well a lead's hard requirements and core duties match the resume: High, Medium-High, Medium or Low.
_Avoid_: score, match rating

**Stale lead**:
A lead still marked New whose posting is over 30 days old, so it is probably closed.
_Avoid_: expired, old

**Shortlist**:
The leads chosen for tailored documents, either automatically by the run's rule or by hand.
_Avoid_: picks, favorites

**Gap**:
Something a posting asks for that the resume doesn't show. It is stated honestly, never written into the resume.
_Avoid_: missing skill, weakness

## Documents

**Base resume**:
The job seeker's resume as it stands, untailored; every tailored resume starts from it.
_Avoid_: master resume, original

**Variant**:
The set of changes that tailors the base resume to one lead.
_Avoid_: version, tailoring

**Tailored resume**:
The resume document built from the base resume plus one variant.
_Avoid_: resume doc, custom resume

**Review verdict**:
The reviewer's ruling on one changed field of a variant: keep, revert to the base wording, or gap.
_Avoid_: approval, rating

**Cover doc**:
The document prepared for one lead with the cover message, answers to the application's questions and questions to ask.
_Avoid_: cover-and-answers doc, cover letter

**Cover message**:
The message inside a cover doc that the job seeker sends with an application.
_Avoid_: cover letter

**[CONFIRM] item**:
A highlighted spot in a cover doc that only the job seeker can settle, such as years with a tool or a salary figure.
_Avoid_: placeholder, TODO

## Runs and spending

**Default action**:
What a run does when the operator names no task: search if one is due, tailor what's missing, or just report.
_Avoid_: auto mode

**Checkpoint**:
The saved progress of a run, so an interrupted run resumes instead of repeating work or spending twice.
_Avoid_: save point

**Phase**:
A step a checkpoint records: started, searched, logged, shortlisted, tailoring, done.
_Avoid_: stage, state

**Budget**:
The most a profile spends on board runs in a month.
_Avoid_: credit, allowance

**Reserve**:
The part of the budget a search never touches; below it, the search is skipped.
_Avoid_: buffer

**Cap**:
The most one board run may spend.
_Avoid_: limit, max
