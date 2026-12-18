#!/usr/bin/env python3
"""Screen job-board results by rule, so the agent reads in full only those that could pass.

Usage:
  python screen_leads.py --results BOARD=URL_OR_FILE [--results ...] --tracker-links FILE
      --today YYYY-MM-DD --window 14 --min-pay 50000 [--rate USD=60 ...]
      [--hybrid-ok "Makati,Taguig"] [--skip-titles "software,tester"] [--dont-claim "SQL,Tableau"]
      --out FILE

BOARD is himalayas, linkedin, indeed or onlinejobsph. A value starting with https:// is the
run's results link (downloaded; the signed link needs no token); anything else is a saved JSON
file of the run's items. --tracker-links is a text file with one tracker Job Link per line.

Writes {"read": [...], "dropped": {reason: count}, "total": N} to --out and prints a one-line
summary. The script drops a result only on a hard fact and keeps it when in doubt; every item in
"read" must be read in full by the agent. Rules: docs/plans/2026-12-18-screen-leads-spec.md.
"""
import argparse, datetime, html, json, re, sys


def get(item, path):
    """item["a"]["b"] for path "a.b", also accepting a flattened "a.b" key; None when missing."""
    if path in item:
        return item[path]
    cur = item
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def plain(text):
    """Description text without HTML tags or entities."""
    return html.unescape(re.sub(r"<[^>]+>", " ", text or "")).strip()


def day(value):
    """YYYY-MM-DD from an ISO date or timestamp; None when missing."""
    return value[:10] if isinstance(value, str) and re.match(r"\d{4}-\d{2}-\d{2}", value) else None


# Each board's field names (spec: "Field mapping"). A field a board doesn't have is left out.
# Himalayas pay is left out on purpose: its salary_period says "year" even for monthly pay
# (a PHP 50,000-a-month post came back as 50,000 a year), so it must never drop a result.
FIELDS = {
    "himalayas": {"link": "source_url", "title": "title", "company": "company_name", "posted": "posted_at",
                  "location": "location", "setup": "work_mode", "description": "description"},
    "linkedin": {"link": "url", "title": "title", "company": "companyName", "posted": "postedDate",
                 "location": "location", "pay_text": "salary", "description": "description"},
    "indeed": {"link": "urls.indeed", "title": "title.text", "company": "company.name", "posted": "dates.posted",
               "location": "location.formatted", "setup": "workArrangement.isRemote",
               "pay_low": "salary.min", "pay_high": "salary.max", "currency": "salary.currency",
               "period": "salary.period", "pay_text": "salary.text", "description": "description.text"},
    "onlinejobsph": {"link": "url", "title": "title", "company": "companyName", "posted": "postedAt",
                     "description": "description", "pay_low": "salaryMin", "pay_high": "salaryMax",
                     "currency": "salaryCurrency", "period": "salaryPeriod", "hours": "hoursPerWeek",
                     "pay_text": "salaryText"},
}


# Months per pay period (the tracker's formula, references/tracker.md column H); hour uses hours per week.
PER_MONTH = {"day": 5 * 52 / 12, "week": 52 / 12, "month": 1, "year": 1 / 12}
PERIOD = {"hourly": "hour", "daily": "day", "weekly": "week", "monthly": "month", "yearly": "year",
          "annual": "year", "annually": "year"}


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def month_top(lead, raw, a):
    """The top of the pay range per month in the minimum's currency; None when it can't be known."""
    top = number(raw["pay_high"]) or number(raw["pay_low"])
    period = (raw["period"] or "").lower()
    period = PERIOD.get(period, period)
    cur = (raw["currency"] or "").upper()
    if top is None or not cur:
        return None
    if period == "hour":
        top *= (number(raw["hours"]) or 40) * 52 / 12
    elif period in PER_MONTH:
        top *= PER_MONTH[period]
    else:
        return None
    if cur != a.currency.upper():
        rate = dict((c.upper(), number(n)) for c, _, n in (r.partition("=") for r in a.rate)).get(cur)
        if not rate:
            return None
        top *= rate
    return round(top)


def normalize(board, item, a):
    f = FIELDS[board]
    raw = {k: get(item, f[k]) if k in f else None for k in
           ("link", "title", "company", "posted", "location", "setup", "pay_low", "pay_high", "currency",
            "period", "hours", "pay_text", "description")}
    if raw["setup"] is True:  # Indeed's isRemote flag
        raw["setup"] = "remote"
    elif not isinstance(raw["setup"], str):
        raw["setup"] = None
    lead = {"board": board, "link": raw["link"], "title": raw["title"] or "", "company": raw["company"],
            "posted": day(raw["posted"]), "location": raw["location"], "setup": raw["setup"],
            "pay_text": raw["pay_text"] or None, "pay_month_top": None,
            "description": plain(raw["description"]), "marks": []}
    lead["pay_month_top"] = month_top(lead, raw, a)
    return lead


def words(csv):
    """A comma-separated option as a list of trimmed, non-empty entries."""
    return [w.strip() for w in csv.split(",") if w.strip()]


def has_word(text, phrase):
    """True when phrase appears in text as whole words (any case); a plural ending counts."""
    return re.search(r"\b" + re.escape(phrase) + r"(?:s|es)?\b", text, re.IGNORECASE) is not None


# Work setup stated outright (spec: "Work setup"). Remote only ever keeps a lead, so it is broad.
REMOTE = re.compile(r"\bremote\b|\bwork(?:ing)? (?:from|at) home\b|\bwfh\b|\bwah\b", re.I)
# LinkedIn strips line breaks, gluing words ("Work setupFully onsite"), so labels may carry a few
# words before their colon ("Work setup & shift: Onsite") and "fully" needs no word boundary.
ONSITE = re.compile(r"(?:setup|arrangement|type)[^:\n|]{0,20}:\s*(?:fully\s+)?on[- ]?site\b|fully\s+on[- ]?site\b"
                    r"|\bon[- ]?site\s+only\b|\b100%\s+(?:on[- ]?site|in[- ]office)\b"
                    r"|\bwork\s+location\s*:\s*in[- ]person\b", re.I)
HYBRID = re.compile(r"(?:setup|arrangement|type)[^:\n|]{0,20}:\s*hybrid\b|\bhybrid\s+(?:setup|work|arrangement|schedule|role)\b"
                    r"|\(hybrid\)", re.I)


def setup(lead):
    """remote / onsite / hybrid statements in the lead, from its setup field and its text."""
    field = (lead.get("setup") or "").lower()
    text = f'{lead["title"]}\n{lead["description"]}'
    return {"remote": "remote" in field or bool(REMOTE.search(text)),
            "onsite": field in ("onsite", "on-site", "on_site") or bool(ONSITE.search(text)),
            "hybrid": "hybrid" in field or bool(HYBRID.search(text))}


def office_city(location, a):
    """True when location names a place beyond the country and outside --hybrid-ok (needs --country)."""
    if not location or not a.country:
        return False
    if any(has_word(location, p) for p in words(a.hybrid_ok)):
        return False
    rest = re.sub(re.escape(a.country), "", location, flags=re.I)
    return bool(re.search(r"[A-Za-z]", rest))


def judge(lead, a, today):
    """The drop reason for a lead, or None; adds marks for the agent to the lead."""
    if any(has_word(lead["title"], w) for w in words(a.skip_titles)):
        return "skipped_title"
    if lead["pay_month_top"] is not None and lead["pay_month_top"] < a.min_pay:
        return "pay_below_minimum"
    said = setup(lead)
    if said["remote"] and (said["onsite"] or said["hybrid"]):
        lead["marks"].append("⚠ Work setup unclear – posting says both remote and onsite")
    elif said["onsite"]:
        return "onsite"
    elif said["hybrid"]:
        place_text = f'{lead.get("location") or ""}\n{lead["description"]}'
        if not any(has_word(place_text, p) for p in words(a.hybrid_ok)):
            return "hybrid_elsewhere"
    elif not said["remote"] and office_city(lead.get("location"), a):
        return "not_remote"
    if lead["posted"] is None:
        lead["marks"].append("⚠ Date unknown")
    else:
        age = (today - datetime.date.fromisoformat(lead["posted"])).days
        if age > 30:
            return "older_than_30_days"
        if age > a.window:
            lead["marks"].append(f"⚠ Older than {a.window} days – confirm it's still open")
    lead["marks"] += [f"Names {t}" for t in words(a.dont_claim) if has_word(lead["description"], t)]
    return None


def load(value):
    """A run's items: downloaded when value is its https:// results link, else read from a file."""
    if value.startswith("https://"):
        import urllib.request
        with urllib.request.urlopen(value, timeout=60) as resp:
            return json.load(resp)
    with open(value, encoding="utf-8") as fh:
        return json.load(fh)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", action="append", required=True, metavar="BOARD=URL_OR_FILE")
    ap.add_argument("--tracker-links", required=True)
    ap.add_argument("--today", required=True)
    ap.add_argument("--window", type=int, default=14)
    ap.add_argument("--min-pay", type=float, default=0)
    ap.add_argument("--currency", default="", help="the minimum pay's currency, e.g. PHP")
    ap.add_argument("--rate", action="append", default=[], metavar="CUR=N",
                    help="units of --currency per 1 CUR, e.g. USD=60")
    ap.add_argument("--country", default="", help="the profile's search country, e.g. Philippines")
    ap.add_argument("--hybrid-ok", default="")
    ap.add_argument("--skip-titles", default="")
    ap.add_argument("--dont-claim", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    today = datetime.date.fromisoformat(a.today)
    seen = {l.strip() for l in open(a.tracker_links, encoding="utf-8") if l.strip()}
    dropped, read, total = {}, [], 0
    for spec in a.results:
        board, _, source = spec.partition("=")
        if board not in FIELDS:
            sys.exit(f"unknown board '{board}': use one of {sorted(FIELDS)}")
        for item in load(source):
            total += 1
            lead = normalize(board, item, a)
            reason = "duplicate" if lead["link"] in seen else judge(lead, a, today)
            if reason:
                dropped[reason] = dropped.get(reason, 0) + 1
                continue
            seen.add(lead["link"])
            read.append(lead)

    json.dump({"read": read, "dropped": dropped, "total": total},
              open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    reasons = ", ".join(f"{k} {v}" for k, v in sorted(dropped.items())) or "none"
    print(f"{total} results: read {len(read)}, dropped {total - len(read)} ({reasons}). Details: {a.out}")


if __name__ == "__main__":
    main()
