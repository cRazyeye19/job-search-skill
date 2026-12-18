# Tools this skill needs, in any agent harness

The skill describes each step by the underlying API operation (Google Drive, Docs and Sheets REST
APIs, and the Apify API), because every harness's Google and Apify tools wrap the same operations
under different names. Find the tools in your harness that perform these operations. If your
harness loads tools on demand, load them before the first step that needs them.

## Contents
- Capabilities
- What still works when something is missing
- Harness notes: Claude Code
- Running unattended
- Other harnesses

## Capabilities

| Capability | Operation | Used for |
|---|---|---|
| Upload a file to Drive, converted to a Google Doc or Sheet | Drive `files.create` with a target mimeType of `application/vnd.google-apps.document` (or `.spreadsheet`) and HTML content | Creating resume and cover docs, and new trackers |
| Read a doc's full structure | Docs `documents.get` (JSON with indexes, styles, `revisionId`) | Input to `scripts/docs_fixup.py`, and edits by position |
| Edit a doc | Docs `documents.batchUpdate`, with `writeControl.requiredRevisionId` | Applying the fix-up, and later edits |
| Export a doc as PDF | Drive `files.export` with `application/pdf` | Checking the finished layout |
| Read and write sheet values and formulas | Sheets `spreadsheets.values.get` / `update` | The tracker's rows |
| Change a sheet's structure | Sheets `spreadsheets.batchUpdate` (`insertDimension`, `updateFilterView`, conditional formats, validation) | Tracker columns and views |
| Run a scraper and read its results | Apify MCP server tools `call-actor`, `get-actor-run`, `get-dataset-items`, `fetch-actor-details`; or the Apify REST API with the account token | Searching job boards |
| Read the Apify balance | `GET https://api.apify.com/v2/users/me/limits` (the Apify MCP server can serve it as a resource) | The budget check before each search |
| Run Python 3.9+ | a shell | The bundled scripts |
| Download a run's results | network access from that shell (HTTPS to api.apify.com) | `screen_leads.py` reading results links; without it, pass saved files |
| Ask the user and wait | the harness's normal chat turn | Setting up a new profile, and choosing a profile when several exist and none was named |

The Apify MCP server (https://mcp.apify.com, or the `@apify/actors-mcp-server` package) is the
same in every harness, so its tool names above are stable.

## What still works when something is missing

- **No Apify access:** no searching. The user can paste job links or postings, and the skill
  screens, logs and tailors for them as usual.
- **No Sheets access:** no tracker. Report leads in the chat and record them in `state.md`.
- **No Docs `documents.get` / `batchUpdate`** (Drive only): resumes can still be created from HTML,
  but the fix-up can't run. Tell the user to set the margins to 0.6 inches left and right and
  0.5 inches top and bottom (File > Page setup).
- **No shell:** the scripts can't run. Build the HTML by following `scripts/make_resumes.py`'s
  layout, and the fix-up requests by following `scripts/docs_fixup.py`. Screen by reading every
  result, applying the rules in `scripts/screen_leads.py`. This is slower and more
  error-prone; prefer a harness with a shell.
- **No PDF export or no way to view a PDF:** read the doc back as text instead, and tell the user
  the layout wasn't checked visually.

## Harness notes: Claude Code

With the claude.ai Google connectors and the Apify MCP server.

- Install path: `~/.claude/skills/joblin/`. The skill also runs as the `/joblin` command.
- Tools load on demand: use ToolSearch, for example `select:` with the names below.
- Google tools (claude.ai connectors): Drive `create_file` (upload: `contentMimeType`
  "text/html"; pass the HTML as a file reference, `base64Content: "sha256:<hash>:<absolute
  path>"`, using the hash `make_resumes.py` prints), `download_file_content` (export),
  `read_file_content`; Docs `read_doc` and `update_doc`; Sheets `get_values`, `update_values`,
  `update_formulas`, `get_spreadsheet`, `update_spreadsheet`. Their full names start with
  `mcp__claude_ai_Google_Drive__`, `mcp__claude_ai_Google_Docs__` and
  `mcp__claude_ai_Google_Sheets__`.
- Drive's `create_file` reports `fileSize` "1" for a new Google Doc. That's normal.
- Large tool results (a `read_doc` is often 75 KB) are saved to a file whose path the result
  gives. Pass that path to `docs_fixup.py`; it accepts the `{"content": {...}}` wrapper.
- The Apify balance: `ReadMcpResourceTool` with server `apify` and the limits URL above.
- The Read tool can open an exported PDF and shows the rendered page.
- If the `anthropic-skills:google-workspace` skill is available, read it before the first Google
  write of a session: it covers general Docs and Sheets API pitfalls this skill doesn't repeat.
- Tailoring and review run best as subagents (the Agent tool), one after the other, each given
  its reference file (`tailoring.md`, `review-variant.md`) and the inputs it lists. The reviewer
  gets the posting, `resume.json` and the variant, never the tailoring agent's reasoning: a fresh
  reader catches stretches the writer talked itself into. In a harness without subagents, run
  both inline; the script check still gates every resume, but the review is weaker there.

## Running unattended

A scheduled run has no one to answer questions, so it takes the default action (SKILL.md
section 3), and its prompt names the profile and, when it isn't `profiles/`, the profiles folder.
- **Cloud runs** (for example Claude Code cloud scheduled tasks) start from fresh copies of
  GitHub repos, so the profiles folder is a private repo cloned beside the skill, and SKILL.md's
  git rules (section 1 and Checkpoints) carry the run's work back. Google tools come from the account's connectors. Apify comes from a connector or from the
  profiles repo's `.mcp.json`; when neither is there, say so in the report and do everything
  else ("What still works").
- **Local runs** (a desktop app's scheduled tasks, or cron with the harness's non-interactive
  mode) use the profiles folder on that machine and run only while it is on.

Setting one up is the operator's job: `docs/scheduling.md`. Background:
`docs/research/skill-composition-and-autonomy.md`.

## Other harnesses

Agent harnesses that support the Agent Skills format (`SKILL.md`) should run this skill if they
have the capabilities above. Their skill folders and tool names differ and change between
releases, so check your harness's documentation. When you set it up in another harness, add a
section here with the tool names you used.
