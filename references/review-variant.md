# Reviewing a tailored resume

A self-contained task, best run with fresh context: by a subagent where the harness has them
(`tools.md`), otherwise inline after tailoring. The reviewer settles every question itself, so
the tailored resume that follows carries no [CONFIRM]. The ground rules in `SKILL.md` apply in full.

**Inputs:** the full posting text, the profile's `resume.json`, and the one `variants.json`
entry to review. The drafter's notes and reasoning stay out: judge the entry against the resume.
**Output:** the corrected entry, saved in `variants.json`, and a gap list for the cover doc.

## Verdicts

Compare each changed field (`headline`, `summary`, every `bullet_text` entry, every skill item)
with what `resume.json` says, and give it one verdict:

| Verdict | When | What to do |
|---|---|---|
| **keep** | `resume.json` supports it: the same duty, scope, tool and result, in other words | Leave it |
| **revert** | It says more than the resume: a bigger scope, a stronger verb ("led" for "helped"), a duty, tool or result the resume doesn't show | Put back the base wording (the original bullet, summary or skill) |
| **gap** | It answers an ask from the posting that the resume is silent on | Take it out of the entry, and add the ask to the gap list |

Read for plain-word stretches especially: a lowercase tool, a team size, "owned" or "managed"
where the resume says "supported." The script already caught new numbers and capitalized
names; the reviewer catches what reads true but isn't on the resume.

## Steps

1. Give every changed field a verdict, with a one-line reason.
2. Apply the **revert** and **gap** verdicts to the entry in `variants.json`.
3. Run `python <skill>/scripts/check_variant.py <profile_dir> --only "<Company>" --posting <posting file>`.
   A posting word it flags is settled already: put back the resume's wording.

**Done when** every changed field has a verdict and the check exits 0. Hand back the gap list.
The gaps go into the cover doc and the lead's Gaps / Watch-outs, never into the resume.
