# Scheduling joblin searches

joblin runs when you ask it to. This guide sets it up to run on a schedule instead, for example
once a week, so new leads and tailored documents are waiting for the job seeker. Set the profile
up first with a normal run: setup asks questions, and a scheduled run can't answer them.

Each scheduled run does what a run does when no task is named: it searches when a search is due,
tailors documents for shortlisted leads, and writes a short report. It never applies for anyone.

## Choose where it runs

| | Cloud scheduled task | Desktop app scheduled task | cron |
|---|---|---|---|
| Runs while your computer is off | Yes | No | No |
| Missed runs | Only if its GitHub access lapses | Caught up once when the app is open again | Skipped |
| Where the profile lives | A private GitHub repo | Your computer | Your computer |
| Setup | About 20 minutes, once | A few minutes | A few minutes, plus testing |

Cloud tasks are covered here for Claude Code (its docs call them routines). Other agent tools
with scheduled cloud runs work the same way if they can clone two GitHub repos and push to one.

## Cloud setup

What you need: a Claude plan that includes Claude Code on the web, a GitHub account, and the
Google Drive, Docs and Sheets connectors connected on claude.ai. Each run counts toward your
plan's usage, like any Claude Code session. Apify charges stay within the profile's budget.

### 1. Move the profile into a private repo

A cloud run starts from fresh copies of GitHub repos, so the profile has to be in one. Never put
it in joblin itself or any public repo: it holds the job seeker's resume and contact details.

```sh
gh repo create your-name/joblin-profiles --private
cd ~/.claude/skills/joblin            # your skill folder
mv profiles /tmp/joblin-profiles-backup
gh repo clone your-name/joblin-profiles profiles
cp -r /tmp/joblin-profiles-backup/alex profiles/
cd profiles && git add alex && git commit -m "Add alex" && git push
```

`profiles/` is in joblin's `.gitignore`, so the clone never mixes with the skill's own files.
From now on, every run on your computer pulls this repo first and pushes after each phase, so local
and cloud runs share one copy. Delete the backup once a run has worked.

### 2. Give Claude access to both repos

Install the Claude GitHub App on `joblin-profiles` and on `joblin` (or your fork of it). The
Claude Code docs, "Claude Code on the web", describe the install and the alternative of
connecting with your `gh` login.

### 3. Make Apify available

The cloud can't use an Apify server you added on your own computer. Use one of these:
- **A claude.ai custom connector** (preferred): in claude.ai's connector settings, add a custom
  connector with the URL `https://mcp.apify.com` and sign in to Apify. In a Team or Enterprise
  organization, an owner may have to allow custom connectors first.
- **An `.mcp.json` in `joblin-profiles`**, with your Apify token stored as a network secret for
  `api.apify.com` and `mcp.apify.com` in the cloud environment, and those hosts added under
  Allowed domains. See the Claude Code docs, "Cloud environments". Check this route with a test
  run (step 6): the docs only promise `.mcp.json` support for tasks with one repository.

Either way, add `api.apify.com` under Allowed domains in the cloud environment's network
settings. The screening script downloads each board's results from there; without it, the run
saves the results through Apify's tools first, which is slower.

### 4. Create the scheduled task

Create it from Claude Code on the web (the docs' "Routines" page shows where). Choose both repos,
the schedule, and keep only the connectors joblin needs: Google Drive, Docs, Sheets, and Apify.
Paste this prompt, with your profile's name:

```text
Read SKILL.md in the joblin repo and follow it. The profiles folder is the joblin-profiles
repo. The profile is alex. No task is named, so take the default action. Push profile commits
to the default branch of joblin-profiles.
```

### 5. Pick the schedule

Once a week, for example Monday at 7:00 in the job seeker's time zone. That costs about $0.07 a
search in Apify charges, around $0.30 a month. A run searches only when the last search was 7 or
more days ago, so scheduling it more often adds tailoring and reports, not searches. A search
looks back 14 days, or 30 after a longer gap, so a missed or late run loses nothing; its leads
just arrive later.

### 6. Test before you rely on it

Click **Run now** and read the run's session from start to end. Check that:
- the tracker has new rows or the report says why not,
- new documents opened in Google Docs,
- `joblin-profiles` has a commit for each phase of the run,
- nothing stopped on a permission prompt. If it did, answer it there, and look in your
  organization's connector settings for tools set to ask every time.

## Running on your own computer

Use this when you'd rather keep the profile off GitHub. The run happens only while the computer
is on and awake.

**Desktop app scheduled task.** Create a local scheduled task in the Claude desktop app with the
prompt `/joblin take the default action for alex`. Click **Run now** once and allow each
permission it asks for, so later runs don't wait on a prompt. The app must be open; runs missed
while it was closed are caught up once. The skill must be installed where the desktop app looks
for skills: on Windows, that's your Windows user folder, not inside WSL.

**cron with `claude -p`.** Add a line like this with `crontab -e` (Mondays at 7:00):

```sh
0 7 * * 1 cd "$HOME/.claude/skills/joblin" && "$HOME/.local/bin/claude" -p "/joblin take the default action for alex" --permission-mode auto --permission-prompts none >> "$HOME/joblin-cron.log" 2>&1
```

Use the full path to `claude`, since cron's `PATH` is short. To pre-approve tools instead of
relying on auto mode, add `--allowedTools` with your Google Drive, Docs and Sheets tools, your
Apify tools and `Bash(python3:*)`. `--permission-prompts none` turns a
prompt no one can answer into a refusal instead of a stalled run; read the log after the first
run for anything refused. Missed runs are skipped. On Windows with WSL, cron runs only while WSL
is running, and Windows stops WSL soon after its last terminal closes, so prefer the desktop app
there.

## Privacy

Moving a profile to GitHub puts the job seeker's resume, contact details and job history in a
private repo. Keep it private, and give access only to people you'd show the resume to. Ask the
job seeker before moving their profile if they aren't you.
