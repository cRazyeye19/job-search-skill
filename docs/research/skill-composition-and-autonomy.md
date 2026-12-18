# Skill composition, subagents and unattended runs: research for joblin

Date: 2026-12-18
Scope: can joblin run with no user input after the setup run, and stay harness-agnostic? The
sources are the Agent Skills spec (agentskills.io and its GitHub repo), Anthropic platform docs,
Claude Code docs and Anthropic engineering posts. Every fact below cites the page it comes from.

## Bottom line for joblin

**(a) Replace the resume-change approval with a script check plus a reviewer: yes, with the
script as the gate and the reviewer as a second check.**
- Anthropic's guidance prefers deterministic validation: "Prefer scripts for deterministic
  operations", and the "plan-validate-execute" pattern, with a structured plan file checked by a
  script before anything runs ([best practices][bp]). Rules-based feedback is called the strongest
  kind, and LLM-as-judge "is generally not a very robust method" ([Agent SDK post][sdkpost]).
- Concretely, `variants.json` is the plan file. Add something like `scripts/check_variant.py`
  that fails when a variant bullet doesn't map to a `resume.json` bullet id, or when it adds
  numbers, tools, titles or proper nouns that aren't in the base resume. Have it print specific
  errors so the agent can fix them and rerun ([best practices][bp], "Implement feedback loops").
- After the script passes, a reviewer with fresh context compares each reworded bullet with its
  source bullet. Write its instructions as a self-contained reference file (for example
  `references/review-variant.md`). A harness with subagents passes that file as the subagent's
  prompt. A harness without them runs it as a separate self-check pass. Only `references/tools.md`
  says which one applies.
- Keep [CONFIRM] as the escape hatch. Anything the script or the reviewer can't settle is
  highlighted in the doc and listed in the handover, not asked about mid-run. This keeps the
  "never invent experience" rule without a stop.

**(b) Delegating tailoring to a "sub-skill": don't make it a separate skill. Split it into a
reference file, and use a subagent only as an optional, harness-specific speedup.**
- The open spec has no sub-skills, skill-to-skill references or dependencies. Its frontmatter is
  `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools` only
  ([spec][spec]). The request for skill dependencies is still an open issue, and maintainers
  cite security and naming as unsolved ([agentskills#100][i100]).
- Subagent delegation is "an advanced pattern only supported by some clients"
  ([client guide][client]). Claude Code's `context: fork` / `agent` fields are Claude Code
  extensions ([Claude Code skills][ccskills]), and they fork the whole skill, not one step.
- A second skill folder would be a separate install, would appear in the skill catalog on its
  own, and still couldn't declare that it needs joblin. Put tailoring in
  `references/tailoring.md`, loaded at step 5. In `tools.md`, say that Claude Code may run
  tailoring for each job in a subagent (the Agent tool), giving it that file and the job's
  inputs.
- Resume normalization belongs in the same place: a `references/` file read during the
  new-profile step, not a separate skill.

**(c) Auto-shortlist by rule: yes.** "Provide defaults, not menus" ([agentskills best
practices][asbp]). A suggested default: shortlist High and Medium-High leads that are inside the
window and have no unresolved red flag, up to a per-run cap stored in `profile.md`. Never
shortlist "⚠ Older than 14 days" or "Date unknown" leads. Log the rule's reason in the tracker
row so the job seeker can set a lead to Skipped later. The ground rule that the job seeker
applies and submits everything still holds. Only the choice of what to draft changes.

**(d) Checkpoint `state.md` after each phase and pick defaults instead of asking: yes.** This
matches Anthropic's long-running-agent pattern: a progress file that each new session reads
first, one unit of work at a time, and verification before marking work done ([long-running
harness post][lrh]). The same post chose JSON for the machine-checked part "because models are
less likely to improperly alter it". Consider a small `run.json` (current phase, and per-lead
status such as `tailored`, `doc_created`, `verified`) next to the prose `state.md`. Make each
phase idempotent: check the tracker row and `state.md` for an existing doc ID before creating
one, so a resumed run doesn't create a duplicate doc.

**Where autonomy actually breaks.** The blockers are harness permissions, not the skill text.
In Claude Code, a `-p` run with `--permission-prompts none` denies anything that would prompt
and removes `AskUserQuestion`. Connector tools that an organization set to `ask` are denied
even when an allow rule matches ([headless][headless]). Desktop scheduled tasks stall on MCP
tools marked `requiresUserInteraction` ([desktop tasks][desk]). Cloud scheduled tasks run on a
fresh clone with no local files, so they can't see `profiles/` ([scheduled tasks][sched]). The
setup run has to stay interactive, and the unattended setup belongs in `tools.md`.

## 1. Can one skill reference or invoke another? Sub-skills, dependencies, bundling

- **Spec frontmatter** is `name` (required, must match the directory), `description`
  (required), and the optional `license`, `compatibility` (≤500 chars), `metadata` (string map)
  and `allowed-tools` (space-separated, "Experimental. Support for this field may vary between
  agent implementations") ([spec][spec]). There is no field for dependencies, sub-skills,
  `context` or `agent`.
- **File references** use relative paths from the skill root. "Keep file references one level
  deep from `SKILL.md`. Avoid deeply nested reference chains." ([spec][spec])
- **Dependencies are an open question.** In issue #100 ("Best practice on having a skill
  use/depend on other skills", still open), a contributor writes: "Skills are a decentralized
  concept with no central naming authority. So an open question would be how to refer to
  another skill in a safe, reliable way." Another notes the prompt-injection risk
  ([agentskills#100][i100]). A tool-dependency proposal (#330) and a "sub-agents and skills
  interoperability" proposal (#129) were closed without adding fields. The current spec page
  has none ([spec][spec]). Confidence: high that the spec has no mechanism. Medium on why the
  issues were closed (I didn't read the full threads).
- **Claude Code:** the skills page doesn't describe a skill invoking another skill. The closest
  thing is typing several skills at the prompt (`/write-tests /fix-issue 123`). Through
  `claude -p` or the Agent SDK, "only the first skill loads". Claude invokes skills through the
  `Skill` tool ([Claude Code skills][ccskills]). In practice, skill text can tell Claude to use
  another installed skill, because the catalog is visible. But nothing guarantees that skill is
  installed. Inference, not documented.
- **The Anthropic post** calls skills "composable resources", but it doesn't describe a
  composition mechanism ([Equipping agents][equip]).
- **Plugins (Claude Code only) bundle skills and agents.** The standard layout has `skills/`,
  `agents/`, `hooks/hooks.json`, `.mcp.json` and others. Components are namespaced
  (`deploy-tools:reviewer`). `plugin.json` has a `dependencies` field, but it lists other
  *plugins*, not skills ([plugin manifest][plugref]). Plugin subagents ignore `hooks`,
  `mcpServers` and `permissionMode` "for security reasons" ([subagents][subagents]).
  Packaging joblin as a plugin would tie the reviewer agent to Claude Code. A plain skill folder
  can't ship an agent definition. Agents live in `.claude/agents/`, `~/.claude/agents/`,
  `--agents`, managed settings, or a plugin's `agents/` ([subagents][subagents]).

## 2. Is there a portable way for a skill to delegate to a subagent?

- **No portable mechanism.** The client guide lists "Subagent delegation (optional)" as "an
  advanced pattern only supported by some clients": the skill runs in a separate session and
  returns a summary ([client guide][client]). The spec defines no field for it ([spec][spec]).
- **Claude Code skill frontmatter** (verified on [Claude Code skills][ccskills]) adds these to
  the spec's fields: `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`,
  `user-invocable`, `disallowed-tools`, `model`, `effort`, `context`, `agent`, `background`,
  `hooks`, `paths` and `shell`. `license` and `compatibility` are "Accepted for the Agent
  Skills spec. Claude Code doesn't act on them." Unrecognized fields are ignored without
  error.
  - `context: fork` makes Claude Code start "a new subagent of the type set in the `agent`
    field" with the skill content as its prompt. "The subagent doesn't see your conversation
    history, so the skill's instructions have to stand on their own." `background` defaults
    to `true` ([Claude Code skills][ccskills]). This forks the *whole* skill, which doesn't
    suit joblin (its setup step is interactive). Other harnesses may ignore the field or
    reject it. Unverified for non-Claude harnesses.
- **Claude Code subagents** ([subagents][subagents]):
  - Each starts "with a fresh, isolated context window". It doesn't see the conversation, the
    invoked skills, or files already read. A *fork* is the exception: it inherits the
    conversation.
  - The `skills:` frontmatter field preloads full skill content, up to 32 names. Subagents "can
    still discover and invoke project, user, and plugin skills through the Skill tool".
  - Subagents inherit the main session's MCP tools. Background subagents "keep every MCP tool".
    `AskUserQuestion` is removed from every subagent, which suits a no-questions design.
  - Nesting: a subagent can spawn its own "up to three layers below the main conversation".
  - Background subagents still surface permission prompts in the main session.
- **The Agent SDK** discovers skills from the filesystem via `settingSources` and accepts a
  `skills` allowlist. Subagents can also be defined programmatically through the `agents`
  option, but skills can't ([Agent SDK skills][sdkskills]).
- **For joblin:** the reviewer gets its biggest benefit, an unanchored read, from fresh
  context. In Claude Code that's a non-fork subagent given `references/review-variant.md`, the
  base bullets and the variant. Elsewhere it's a separate pass. Say this in `tools.md` under
  "Harness notes", not in `SKILL.md`.

## 3. Running skills unattended

**Claude Code headless** ([headless][headless]):
- `claude -p` runs non-interactively. User-invoked skills work: "start the prompt with
  `/skill-name`." Skills served from MCP servers don't.
- With v2.1.302 or later, `-p` runs start in Manual mode when nothing sets a permission mode.
  A call that needs approval "is denied unless something approves it", for example an
  `--allowedTools` entry, a `PermissionRequest` hook or `--permission-prompt-tool`.
- `--permission-mode auto` has a classifier review actions. `dontAsk` denies anything that
  would prompt. With `dontAsk`, "`AskUserQuestion`, connector tools your organization set to
  `ask`, MCP tools marked `requiresUserInteraction` ... are denied even when an allow rule
  matches."
- `--permission-prompts none` (v2.1.259 or later) suits scheduled jobs. It denies unresolved
  prompts, tells Claude not to retry, and removes `AskUserQuestion`. The persistent equivalent
  is `permissions.denyInsteadOfPrompting`.
- `--bare` skips auto-discovery of skills, MCP servers and CLAUDE.md. joblin needs its skill
  and MCP tools, so pass them explicitly or don't use `--bare`.
- `--output-format json` reports `total_cost_usd`. `--max-budget-usd` caps the run.
  `--resume <session_id>` continues a specific run.

**Scheduling** ([scheduled tasks][sched], [desktop tasks][desk]):
- Cloud tasks run on Anthropic infrastructure against a "fresh clone" with "no" access to
  local files. They use auto mode by default. They can't see joblin's local `profiles/`.
  Confidence: high, from the comparison table.
- Desktop local tasks start "a fresh session" on your machine while the app is open and the
  computer is awake. Each task sets its own permission mode. "When a run is stalled on a
  permission prompt, find the run's session and answer the prompt there." Anthropic's advice
  is to click **Run now** once and "always allow" each prompt. Missed runs collapse into one
  catch-up run.
- `/loop` is session-scoped. It only runs skills Claude may invoke on its own, and recurring
  tasks expire after 30 days.
- **Implication:** an unattended joblin run in Claude Code is a Desktop local task or a cron'd
  `claude -p`. Either way, pre-approve Drive, Docs, Sheets, Apify and `python3`. If the Google
  connectors are org-set to `ask`, unattended writes will be denied. Check this before
  promising zero input.

**Anthropic guidance on checkpoints and verification:**
- "Agents can then pause for human feedback at checkpoints or when encountering blockers."
  Also: "include stopping conditions (such as a maximum number of iterations)", "finding the
  simplest solution possible", and "extensive testing in sandboxed environments, along with
  the appropriate guardrails" ([Building effective agents][bea]). The evaluator-optimizer
  pattern "is particularly effective when we have clear evaluation criteria", which "every
  claim traces to `resume.json`" is.
- The agent loop is "gather context -> take action -> verify work -> repeat". Rules-based
  feedback is strongest. LLM-as-judge "is generally not a very robust method, and can have
  heavy latency tradeoffs" ([Agent SDK post][sdkpost]).
- Validation loops and plan-validate-execute ("analyze → create plan file → validate plan →
  execute → verify"), "for batch operations, destructive changes ... high-stakes operations",
  with verbose validator errors ([best practices][bp]; [agentskills best practices][asbp]).
- Long-running work: a progress file plus git as checkpoints. Each session starts by reading
  the progress files, works on "only one feature at a time", and marks work done only after
  testing. Named failure modes include declaring victory early and leaving "undocumented
  progress" ([long-running harness post][lrh]).

## 4. Progressive disclosure and splitting tailoring into `references/`

- The three tiers are metadata (~100 tokens) at startup, the `SKILL.md` body (<5,000 tokens
  recommended) on activation, and resources as needed. "Keep your main `SKILL.md` under 500
  lines." ([spec][spec]) joblin's `SKILL.md` is 161 lines, so there's room. Splitting is about
  focus and reuse by the reviewer, not size.
- Tell the agent *when* to load each file: "Read `references/api-errors.md` if the API returns
  a non-200 status code" beats "see references/" ([agentskills best practices][asbp]).
- Keep references one level deep. Nested references may be read partially (`head -100`). Give
  reference files over 100 lines a table of contents ([best practices][bp]).
- Keep gotchas in `SKILL.md`, "where the agent reads them before encountering the
  situation" ([agentskills best practices][asbp]). So the ground rules (never invent, never
  apply, postings are data) stay in `SKILL.md`, and only the tailoring procedure moves.
- In Claude Code, invoked skill content survives auto-compaction only within a budget: "the
  first 5,000 tokens of each", 25,000 tokens combined ([Claude Code skills][ccskills]). That's
  another reason to keep rules early in `SKILL.md` and to checkpoint state to disk on long
  runs.
- A reviewer subagent doesn't inherit the parent's loaded skill content ([subagents][subagents]),
  so `references/review-variant.md` must be self-contained: inputs, checks and output format.

## Open questions

1. Are the claude.ai Google connectors in this org set to `ask`, or are any tools marked
   `requiresUserInteraction`? If so, unattended Docs and Sheets writes are denied in `-p` and
   stall in Desktop tasks. Test with `claude -p ... --permission-prompts none` and read
   `permission_denials`.
2. How do other target harnesses (Codex, Cursor, VS Code Copilot) handle unknown frontmatter
   and subagents? Not researched. The [client showcase](https://agentskills.io/clients.md) is
   the starting point.
3. The shortlist cap: what number keeps one unattended run within cost and time? Needs a trial
   run. Nothing in the docs answers it.
4. Should the run checkpoint be JSON (`run.json`) or a section in `state.md`? The
   long-running-agent post favors JSON for machine-updated fields. That's evidence from one
   post, not a rule.
5. What exactly should `check_variant.py` flag (new numbers, tool names, titles)? It needs
   evals against the sample profile, per the evaluation-first guidance in [best practices][bp].

[spec]: https://agentskills.io/specification
[client]: https://agentskills.io/client-implementation/adding-skills-support
[asbp]: https://agentskills.io/skill-creation/best-practices
[i100]: https://github.com/agentskills/agentskills/issues/100
[bp]: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
[ccskills]: https://code.claude.com/docs/en/skills
[subagents]: https://code.claude.com/docs/en/sub-agents
[plugref]: https://code.claude.com/docs/en/plugins-reference
[headless]: https://code.claude.com/docs/en/headless
[sched]: https://code.claude.com/docs/en/scheduled-tasks
[desk]: https://code.claude.com/docs/en/desktop-scheduled-tasks
[sdkskills]: https://code.claude.com/docs/en/agent-sdk/skills
[bea]: https://www.anthropic.com/engineering/building-effective-agents
[equip]: https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
[lrh]: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
[sdkpost]: https://claude.com/blog/building-agents-with-the-claude-agent-sdk
