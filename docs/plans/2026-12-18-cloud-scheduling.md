# Plan: cloud scheduling (joblin 0.6.0)

Date: 2026-12-18
Status: Tasks 1–5 done in 0.6.0; Task 6 (rollout) in progress.

## Goal

A joblin search can run on a schedule as a Claude Code cloud scheduled task, with the computer
off. Local runs and the setup step work exactly as they do today, and anyone who doesn't want
scheduling has nothing new to set up.

## Decisions this plan carries out

From the design conversation on 2026-12-18:

- **Profiles can live in a private git repo.** The owner keeps them in a private repo (in this
  plan, `joblin-profiles`). The local `profiles/` folder becomes a clone of it. `profiles/` stays
  in `.gitignore`, so the public repo never sees it.
- **Where profiles are:** `profiles/` in the skill folder, unless the user or the task prompt
  names another folder. No environment variable, no settings file.
- **Sync rule:** if the profiles folder is a git repo, a run pulls before it reads anything,
  and commits and pushes each time it writes `run.json` (after each phase) and at the end. A
  rejected push stops the run with a report; it never merges on its own.
- **Loading the skill in the cloud:** the task prompt says to read `joblin/SKILL.md` and follow
  it. The public repo's layout doesn't change (no `.claude/skills/` folder).
- **Apify in the cloud:** a claude.ai custom connector if the organization allows one;
  otherwise an `.mcp.json` in the private profiles repo with the token as a cloud network
  secret. Google Drive, Docs and Sheets are already claude.ai connectors, so cloud runs get them.
- **Setup stays local-first:** the setup step still creates profiles locally. Moving a profile
  to a private repo is a manual step in the guide.
- **Scripts don't change.** None of them hard-codes `profiles/`; they take paths as arguments.
- **Guide:** a new `docs/scheduling.md` for any joblin user. Cloud first; a short local section
  (desktop app scheduled tasks, cron with `claude -p`) with the warning that cron only fires
  while the machine, and WSL on Windows, is running. Recommends one search a week (Monday
  mornings), matching the default action's 7-day rule; the 14/30-day window covers missed runs.

## Facts this plan relies on

From the Claude Code docs (routines, cloud environments, Claude Code on the web), read
2026-12-18:

- A cloud run clones the chosen GitHub repos (private ones need the Claude GitHub App or a
  `gh` token with access) and starts from each default branch. It pushes to a `claude/` branch
  unless the prompt names another branch.
- All the account's claude.ai connectors are included by default, with writes. MCP servers
  added with `claude mcp add` stay on the local machine and aren't available. A committed
  `.mcp.json` is read for a task with one repository.
- Network access starts at Limited (package registries, GitHub and similar). Other hosts must be
  added under Allowed domains. Network secrets are added by Anthropic's proxy to requests for the
  hosts you list.
- Cloud runs start in auto mode. Python 3 is preinstalled. The minimum interval is 1 hour. Runs
  count toward the plan's usage limits.

**Still unknown, settled by the test run (Task 6):** whether the organization's connector
settings allow unattended Google writes, where the cloned repos sit in the VM (the prompt must
name the profiles folder correctly), and whether a `.mcp.json` is read when a task has two
repositories (the docs only promise it for one). If it isn't, the Apify fallback needs another
route.

## Out of scope

A Runs tab in the tracker, learning from skipped leads, any change to
search terms (OnlineJobsPH stays on the shared 4 terms), and a setup step that creates repos.

## Test seams

No script changes, so no new script tests. The existing suite must still pass
(`python3 -m unittest discover -s tests`), including the guard that SKILL.md has no
`$<number>`, plus skill-creator's `scripts.quick_validate`. The SKILL.md and reference changes
are checked by the scenario walk-through in Task 5 and by the real cloud runs in Task 6.

---

## Task 1: SKILL.md

- **Profiles location** (top of the file): profiles are in `profiles/<name>/` in the skill
  folder, unless the user or the task prompt names another profiles folder. Use that folder
  everywhere this file says `profiles/`.
- **Privacy wording:** "never copy them into anything shared" gets one exception: a private
  repo the owner set up for their profiles.
- **Start of run** (step 1.1): before listing profiles, if the profiles folder is a git repo,
  pull. If the pull fails or leaves conflicts, stop and report; don't search.
- **Checkpoints:** after writing `run.json`, if the profiles folder is a git repo, commit that
  profile's changes (message: phase name and date) and push. A rejected push stops the run with
  a report that says which phase was saved locally. Commit only files inside the profile folder.
- Use the `mattpocock-skills:writing-for-agents` skill for the wording; keep SKILL.md under its
  current length budget.

## Task 2: references/tools.md, "Running unattended"

Rewrite the section for the agent doing a run:
- A scheduled run's prompt names the profiles folder; use it.
- In a cloud run, Apify comes from a connector or the profiles repo's `.mcp.json`; when neither
  is there, say so in the run summary and do the rest (the "What still works" list).
- A run with no one watching never waits on a question: the default action applies.
- Point to `docs/scheduling.md` for setup. Remove the sentence that says cloud tasks can't run
  a search.

## Task 3: docs/scheduling.md (new)

For a person setting up scheduled runs. Generic examples only (`alex`, `your-name`).
1. **Choose where it runs:** a table comparing cloud, desktop app and cron (needs the computer
   on, where the profile lives, setup effort).
2. **Cloud setup:**
   - Create a private repo, move the profile folder into it, clone it back into `profiles/`.
   - Install the Claude GitHub App on the private repo and on joblin (or your fork).
   - Connect Google Drive, Docs and Sheets on claude.ai.
   - Add Apify as a custom connector, or use the `.mcp.json` and network secret fallback (with
     `api.apify.com` added under Allowed domains).
   - Create the scheduled task: both repos, the prompt below, the schedule.
   - Click **Run now** once and read the result before relying on the schedule.
   - The task prompt, ready to paste: read `joblin/SKILL.md` and follow it; the profiles folder
     is `joblin-profiles/`; the profile is `<name>`; push to the default branch.
3. **Running on your own machine:** desktop app scheduled tasks (app open, computer awake;
   missed runs collapse into one catch-up run) and cron with `claude -p` (machine on; on
   Windows, WSL must be running; missed runs are skipped). Pre-approve the Google tools, Apify
   and `python3`.
4. **How often:** once a week; what a missed run means (the next one searches 30 days).
5. **Privacy:** what moving a profile to GitHub means (personal data in a private repo); keep it
   private and don't add collaborators you wouldn't show the resume to.

## Task 4: README and CHANGELOG

- README "Profiles and privacy": profiles can also live in a private repo; link to the guide.
- README settings table: "Searches" says the skill runs when asked or on a schedule
  (`docs/scheduling.md`); default stays Weekly.
- CHANGELOG: 0.6.0 entry.

## Task 5: Checks and scenario walk-through

Run the tests and the validator. Walk these through against the new text:
1. Local run, `profiles/` not a git repo: nothing changes.
2. Local run, `profiles/` is a clone: pull, run, a push after each phase.
3. Cloud run, prompt names `joblin-profiles/`: profile found, pushes go to main.
4. Push rejected after the search phase: run stops, reports the phase saved locally.
5. Cloud run with no Apify: says so, does everything else.

Before any push of the public repo: scan tracked files for the job seeker's name, employers, city
and email; nothing from `profiles/` staged.

## Task 6: Rollout (each step needs the owner's go-ahead)

1. Create the private repo `joblin-profiles` under the owner's GitHub account with `gh`. Show
   the file list, then copy the profile in and push.
2. Replace the local `profiles/` with a clone of it; run the tests.
3. Check whether the organization allows a custom Apify connector; set up Apify for the cloud.
4. **Test cloud run, no search:** read the Apify balance, read the tracker, create and delete a
   blank Google Doc, commit a one-line note to the profiles repo. Record what worked and any
   permission denials in `state.md`.
5. One full run with **Run now**; check the tracker, docs, run log and pushes.
6. Turn on the schedule: Monday mornings.
7. Update `docs/scheduling.md` with anything the test runs corrected.
