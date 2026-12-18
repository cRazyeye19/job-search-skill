#!/usr/bin/env python3
"""Check tailored resume variants against the base resume before any doc is built.

Usage:
  python check_variant.py <profile_dir> [--only NAME ...] [--posting FILE]

Reads <profile_dir>/resume.json and <profile_dir>/variants.json (shapes in make_resumes.py).
Prints "ok: <name>" for each clean variant and exits 0. Otherwise prints one line per problem,
"<variant>: <field>: <problem>", and exits 1. Fix the variant and run it again until it exits 0.

With --posting (the posting's text), a word of 4+ letters in a changed field that the posting
uses and the resume never does is a problem too: borrowing the posting's words is how a resume
claims more than it shows ("recurring" failure points, audits "of customer interactions").

This is the mechanical half of the check. It can't judge plain-word stretches (a lowercase tool,
a duty described bigger than it was); the review in references/review-variant.md covers those.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_resumes import VariantError, apply_variant  # noqa: E402


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def numbers(text):
    return {n.replace(",", "") for n in NUMBER.findall(text)}


CAPITALIZED = re.compile(r"\b[A-Z][A-Za-z0-9+#]*")


def on_resume(term, corpus):
    """True when the term, or its singular, starts a word somewhere in the resume (any case)."""
    t = term.lower()
    forms = {t, t[:-1]} if len(t) > 3 and t.endswith("s") else {t}
    return any(re.search(r"\b" + re.escape(f), corpus.lower()) for f in forms)


def new_terms(text, corpus):
    """Capitalized words and acronyms in text that the resume never uses.

    The first word of a sentence, or after "|" or ":", is skipped unless it's an acronym:
    those are capitalized by position, not because they name something."""
    text = text.replace("**", "")
    found = []
    for m in CAPITALIZED.finditer(text):
        word, before = m.group(), text[:m.start()].rstrip()
        acronym = len(word) > 1 and word.isupper()
        if not acronym and (not before or before[-1] in ".!?:|"):
            continue
        if not on_resume(word, corpus) and word not in found:
            found.append(word)
    return found


GLUE = {"and", "or", "of", "the", "a", "an", "in", "for", "to", "with", "on"}


def unsupported_skills(groups, corpus):
    """Skill items with a word (other than glue words) that the resume never uses."""
    out = []
    for g in groups:
        for item in (i.strip() for i in g["items"].split(",")):
            words = re.findall(r"[A-Za-z0-9+#]+", item)
            if any(w.lower() not in GLUE and not on_resume(w, corpus) for w in words):
                out.append(item)
    return out


COMMON = {
    "that", "this", "these", "those", "with", "from", "into", "onto", "over", "under", "than", "then",
    "they", "them", "their", "there", "here", "have", "has", "had", "been", "being", "were", "will",
    "would", "could", "should", "also", "more", "most", "much", "many", "such", "each", "every", "both",
    "other", "which", "while", "when", "where", "what", "your", "ours", "about", "across", "through",
    "within", "without", "using", "used", "very", "only", "well", "make", "made", "work", "working",
    "years", "year", "team", "teams", "role", "including", "strong",
}


def echoes(text, corpus, posting):
    """Words in text that the posting uses and the resume doesn't (plurals count, common words skipped)."""
    found = []
    for w in re.findall(r"[A-Za-z]{4,}", text.replace("**", "")):
        lw = w.lower()
        if lw in COMMON or lw in found or on_resume(lw, corpus):
            continue
        stem = lw[:-1] if len(lw) > 4 and lw.endswith("s") else lw
        if re.search(r"\b" + re.escape(stem), posting):
            found.append(lw)
    return found


def changed_fields(v):
    """(field, label, text) for every field a variant writes in its own words."""
    out = [(f, "", v[f]) for f in ("headline", "summary") if v.get(f)]
    out += [("bullet_text", f"{bid}: ", t) for bid, t in v.get("bullet_text", {}).items()]
    out += [(f, f"{g['label']}: ", g["items"]) for f in ("skills_prepend", "skills") for g in v.get(f, [])]
    return out


def resume_text(base):
    """Every text field of the base resume, joined, without bold markers."""
    parts = [base["headline"], base["summary"]]
    for emp in base["employers"]:
        parts.append(emp["name"])
        for role in emp["roles"]:
            parts += [role["title"], role["dates"]] + [b["text"] for b in role["bullets"]]
    parts += [f'{s["label"]} {s["items"]}' for s in base["skills"]]
    parts += [f'{e["school"]} {e["degree"]} {e["right"]}' for e in base["education"]]
    return "\n".join(parts).replace("**", "")


def problems(base, v, posting=None):
    """Return (field, problem) pairs for one variant; posting is the posting's text, if given."""
    out = []
    corpus = resume_text(base)
    originals = {b["id"]: b["text"] for e in base["employers"] for r in e["roles"] for b in r["bullets"]}

    for field, value in v.items():
        if "[CONFIRM]" in json.dumps(value):
            out.append((field, "contains [CONFIRM]: settle it (keep, revert or gap) before building"))
    for field in ("headline", "summary"):
        new = numbers(v.get(field, "")) - numbers(corpus)
        if new:
            out.append((field, f"numbers not on the resume: {', '.join(sorted(new))}"))
        terms = new_terms(v.get(field, ""), corpus)
        if terms:
            out.append((field, f"terms not on the resume: {', '.join(terms)}"))
    for bid, text in v.get("bullet_text", {}).items():
        if bid in originals:
            new = numbers(text) - numbers(originals[bid])
            if new:
                out.append(("bullet_text", f"{bid}: numbers not in the original bullet: {', '.join(sorted(new))}"))
            terms = new_terms(text, corpus)
            if terms:
                out.append(("bullet_text", f"{bid}: terms not on the resume: {', '.join(terms)}"))
    for field in ("skills_prepend", "skills"):
        for item in unsupported_skills(v.get(field, []), corpus):
            out.append((field, f"{item}: a word in this skill isn't on the resume"))
    if posting:
        for field, label, text in changed_fields(v):
            words = echoes(text, corpus, posting.lower())
            if words:
                out.append((field, f"{label}posting words not on the resume: {', '.join(words)}"))
    try:
        apply_variant(base, v)
    except VariantError as e:
        msg = str(e)
        out.append((msg.split()[0], msg))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("profile_dir")
    ap.add_argument("--only", nargs="*", help="variant names to check (default: all)")
    ap.add_argument("--posting", help="the posting's text, to catch words borrowed from it")
    a = ap.parse_args()
    posting = open(a.posting, encoding="utf-8").read() if a.posting else None
    base = json.load(open(os.path.join(a.profile_dir, "resume.json"), encoding="utf-8"))
    variants = json.load(open(os.path.join(a.profile_dir, "variants.json"), encoding="utf-8"))
    failed = False
    for name, v in variants.items():
        if a.only and name not in a.only:
            continue
        found = problems(base, v, posting)
        for field, problem in found:
            print(f"{name}: {field}: {problem}")
        if found:
            failed = True
        else:
            print(f"ok: {name}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
