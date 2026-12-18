#!/usr/bin/env python3
"""Render a profile's resume.json (+ variants.json) into HTML files for Google Drive import.

Uploading an HTML file to Google Drive with conversion to a Google Doc (Drive API files.create,
target type application/vnd.google-apps.document) turns it into a native, editable doc.
After creating a doc, run docs_fixup.py on its Docs API documents.get JSON: the import ignores
page margins and scales table widths, so those are fixed through the Docs API.

Usage:
  python make_resumes.py <profile_dir> [--out DIR] [--only NAME ...]

Reads <profile_dir>/resume.json and, if present, <profile_dir>/variants.json.
Writes one HTML file per output to --out (default: a new temporary folder, so build files never
land in the skill folder; pass your session's temporary or scratch folder as --out if it has one):
  BASE.html            the faithful copy of the resume
  <variant name>.html  one per variant
Prints each path with its sha256 (some harnesses upload a local file by its hash and path).

resume.json shape (text fields may use **bold** markers):
{
  "name": "...", "contact_line": "...", "headline": "...", "summary": "...",
  "employers": [{"name": "...", "roles": [{"title": "...", "dates": "...",
      "bullets": [{"id": "short-key", "text": "..."}]}]}],
  "skills": [{"label": "...", "items": "comma, separated, list"}],
  "education": [{"school": "...", "degree": "...", "right": "Country • dates"}]
}

variants.json shape: {"<Company>": {
  "headline": "...", "summary": "...",          optional replacements
  "education_first": true,                       optional, moves Education under the summary
  "bullet_order": {"<role title>": ["id", ...]}, optional, must list every bullet id of that role
  "bullet_text": {"<id>": "new text"},           optional rewording of single bullets
  "skills_prepend": [{"label": ..., "items": ...}],  optional new first group(s)
  "skills": [...]                                optional full replacement of the skills list
}}
Never put a claim in a variant that the base resume doesn't support; mark doubtful ones [CONFIRM].
"""
import argparse, copy, hashlib, html, json, os, sys, tempfile

FONT = "font-family:Roboto,Arial,sans-serif;"
# Content width on US Letter with the margins docs_fixup.py sets (612pt - 2*43pt).
CONTENT_PT, RIGHT_COL_PT = 526, 186


def rich(s):
    parts = html.escape(s).split("**")
    out = "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parts))
    return out.replace("[CONFIRM]", '<span style="background-color:#ffff00">[CONFIRM]</span>')


def p(inner, extra=""):
    return f'<p style="{FONT}font-size:10pt;margin:0 0 6pt 0;{extra}">{inner}</p>'


def section(title):
    return (f'<h2 style="{FONT}font-size:10pt;font-weight:normal;color:#444444;'
            f'margin-top:14pt;margin-bottom:4pt">{html.escape(title)}</h2>')


def two_col(left, right, bold=True, size="11pt"):
    """Left text with right-aligned text on one line, as a borderless 2-cell table."""
    lw = CONTENT_PT - RIGHT_COL_PT
    wrap = (lambda s: f"<b>{rich(s)}</b>") if bold else rich
    td = f"{FONT}border:none;padding:0;font-size:{size}"
    return (f'<table style="width:{CONTENT_PT}pt;border-collapse:collapse;border:none"><tr>'
            f'<td width="{lw}" style="{td};width:{lw}pt">{wrap(left)}</td>'
            f'<td width="{RIGHT_COL_PT}" style="{td};width:{RIGHT_COL_PT}pt;text-align:right">{wrap(right)}</td>'
            f'</tr></table>')


def education(d):
    out = [section("EDUCATION")]
    for e in d["education"]:
        out.append(p(f"<b>{rich(e['school'])}</b>", "margin:0;font-size:11pt"))
        out.append(two_col(e["degree"], e["right"], bold=False, size="10pt"))
    return "".join(out)


def apply_variant(base, v):
    d = copy.deepcopy(base)
    for k in ("headline", "summary"):
        if v.get(k):
            d[k] = v[k]
    d["education_first"] = bool(v.get("education_first"))
    order, texts = v.get("bullet_order", {}), v.get("bullet_text", {})
    seen = set()
    for emp in d["employers"]:
        for role in emp["roles"]:
            bullets = [{"id": b["id"], "text": texts.get(b["id"], b["text"])} for b in role["bullets"]]
            seen.update(b["id"] for b in bullets)
            if role["title"] in order:
                by_id = {b["id"]: b for b in bullets}
                ids = order[role["title"]]
                if sorted(ids) != sorted(by_id):
                    sys.exit(f"bullet_order for '{role['title']}' must list exactly: {sorted(by_id)}")
                bullets = [by_id[i] for i in ids]
            role["bullets"] = bullets
    unknown = set(texts) - seen
    if unknown:
        sys.exit(f"bullet_text names unknown bullet ids: {sorted(unknown)}")
    if "skills" in v:
        d["skills"] = v["skills"]
    d["skills"] = v.get("skills_prepend", []) + d["skills"]
    return d


def render(d):
    h = [f'<html><head><meta charset="utf-8"><title>Resume</title></head><body style="{FONT}">',
         f'<h1 style="{FONT}font-size:20pt;text-align:center;margin:0">{html.escape(d["name"])}</h1>',
         p(rich(d["contact_line"]), "text-align:center"),
         p(f"<b>{rich(d['headline'])}</b>", "font-size:11pt;margin-top:12pt"),
         p(rich(d["summary"]))]
    if d.get("education_first"):
        h.append(education(d))
    h.append(section("WORK EXPERIENCE"))
    for emp in d["employers"]:
        h.append(p(f"<b>{rich(emp['name'])}</b>", "font-size:11pt;margin:0"))
        for role in emp["roles"]:
            h.append(two_col(role["title"], role["dates"]))
            h.append('<ul style="margin-top:2pt">' + "".join(
                f'<li style="{FONT}font-size:10pt">{rich(b["text"])}</li>' for b in role["bullets"]) + "</ul>")
    h.append(section("SKILLS"))
    h.append("<ul>" + "".join(
        f'<li style="{FONT}font-size:10pt"><b>{rich(s["label"])}:</b> {rich(s["items"])}</li>'
        for s in d["skills"]) + "</ul>")
    if not d.get("education_first"):
        h.append(education(d))
    h.append("</body></html>")
    return "\n".join(h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("profile_dir")
    ap.add_argument("--out")
    ap.add_argument("--only", nargs="*", help="names to build (BASE and/or variant names)")
    a = ap.parse_args()
    base = json.load(open(os.path.join(a.profile_dir, "resume.json"), encoding="utf-8"))
    vpath = os.path.join(a.profile_dir, "variants.json")
    variants = json.load(open(vpath, encoding="utf-8")) if os.path.exists(vpath) else {}
    out = a.out or tempfile.mkdtemp(prefix="resumes-")
    os.makedirs(out, exist_ok=True)
    docs = {"BASE": base} | {n: apply_variant(base, v) for n, v in variants.items()}
    for name, d in docs.items():
        if a.only and name not in a.only:
            continue
        path = os.path.abspath(os.path.join(out, f"{name}.html"))
        data = render(d).encode("utf-8")
        open(path, "wb").write(data)
        print(f"{hashlib.sha256(data).hexdigest()}  {path}")


if __name__ == "__main__":
    main()
