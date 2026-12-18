# Tailoring a resume to one posting

A self-contained task: it can run inline or be handed to a subagent (see `tools.md`). It writes one
entry in `variants.json` and nothing else. The ground rules in `SKILL.md` apply in full.

**Inputs:** the full posting text saved to a file (in a temporary folder, never the skill
folder), the profile's `resume.json` and `profile.md`, and the company name to use as the
variant's key.
**Output:** one `variants.json` entry under that key that passes `check_variant.py`.

## Steps

1. **List the posting's top asks**: the 5 to 8 duties, skills and tools it stresses most, in its
   own words. Note which ones `resume.json` shows and which it doesn't.
2. **Draft the entry** (fields documented in `scripts/make_resumes.py`):
   - `headline`: the target role, in the posting's title words where the resume uses them too,
     followed by 2 or 3 of its asks that the resume shows.
   - `summary`: the base summary, reordered so the asks the resume meets come first.
   - `bullet_order`: for each role, the bullets that match the asks come first. List every
     bullet id of that role.
   - `bullet_text`: reword single bullets into the posting's terms where the bullet already
     says the same thing. Keep every number exactly as the original bullet has it.
   - `skills_prepend`: one group that leads with the posting's skills the resume shows, built
     from words already on the resume.
   - `education_first`: true only when the posting puts a degree first.

   Build every claim from the resume's own words. An ask the resume doesn't show goes on a gap
   list for the cover doc, not into the variant.
3. **Run the check:**
   `python <skill>/scripts/check_variant.py <profile_dir> --only "<Company>" --posting <posting file>`.
   Each line it prints names a field and the term, number or posting word that isn't on the
   resume: switch to the resume's wording, or move the ask to the gap list. Run it again.

**Done when** the check prints `ok: <Company>` and exits 0. Hand back the gap list with the entry.
