"""screen_leads.py, tested through its command line on small fictional results files (no network)."""
import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "screen_leads.py")
TODAY = "2026-12-18"


def ojph(id_, title="Quality Analyst", posted="2026-12-15T02:00:00.000Z", **extra):
    """One OnlineJobsPH item in the Actor's field shape."""
    item = {"id": id_, "url": f"https://www.onlinejobs.ph/jobseekers/job/quality-analyst-{id_}",
            "title": title, "companyName": None, "postedAt": posted, "salaryText": None,
            "salaryMin": None, "salaryMax": None, "salaryCurrency": None, "salaryPeriod": None,
            "hoursPerWeek": None, "description": "Audit chats against our scorecard. Remote, work from home."}
    item.update(extra)
    return item


def screen(results, tracker=(), *options):
    """Run the script on {board: [items]}; return (exit code, output JSON, stdout)."""
    with tempfile.TemporaryDirectory() as d:
        args = [sys.executable, SCRIPT, "--today", TODAY, "--window", "14", "--min-pay", "50000",
                "--currency", "PHP", "--rate", "USD=60", "--out", os.path.join(d, "out.json")]
        for board, items in results.items():
            path = os.path.join(d, f"{board}.json")
            json.dump(items, open(path, "w", encoding="utf-8"))
            args += ["--results", f"{board}={path}"]
        links = os.path.join(d, "links.txt")
        open(links, "w", encoding="utf-8").write("\n".join(tracker))
        args += ["--tracker-links", links, *options]
        r = subprocess.run(args, capture_output=True, text=True)
        out_path = os.path.join(d, "out.json")
        out = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else None
        return r.returncode, out, r.stdout + r.stderr


def titles(out):
    return [i["title"] for i in out["read"]]


class Shape(unittest.TestCase):
    def test_a_result_comes_back_with_the_standard_fields(self):
        code, out, log = screen({"onlinejobsph": [ojph(1)]})
        self.assertEqual(code, 0, log)
        self.assertEqual(out["total"], 1)
        item = out["read"][0]
        self.assertEqual(item["board"], "onlinejobsph")
        self.assertEqual(item["link"], "https://www.onlinejobs.ph/jobseekers/job/quality-analyst-1")
        self.assertEqual(item["title"], "Quality Analyst")
        self.assertEqual(item["posted"], "2026-12-15")
        self.assertIn("scorecard", item["description"])
        self.assertEqual(item["marks"], [])

    def test_the_summary_line_has_counts_not_descriptions(self):
        _, _, log = screen({"onlinejobsph": [ojph(1)]})
        self.assertIn("read 1", log)
        self.assertNotIn("scorecard", log)


class Duplicates(unittest.TestCase):
    def test_a_link_already_in_the_tracker_is_dropped(self):
        _, out, _ = screen({"onlinejobsph": [ojph(1), ojph(2)]},
                           ["https://www.onlinejobs.ph/jobseekers/job/quality-analyst-1"])
        self.assertEqual([i["link"][-1] for i in out["read"]], ["2"])
        self.assertEqual(out["dropped"]["duplicate"], 1)

    def test_the_same_link_twice_in_one_run_is_kept_once(self):
        _, out, _ = screen({"onlinejobsph": [ojph(1), ojph(1)]})
        self.assertEqual(len(out["read"]), 1)
        self.assertEqual(out["dropped"]["duplicate"], 1)



class Dates(unittest.TestCase):
    def test_older_than_30_days_is_dropped(self):
        _, out, _ = screen({"onlinejobsph": [ojph(1, posted="2026-11-17T00:00:00.000Z")]})
        self.assertEqual(out["read"], [])
        self.assertEqual(out["dropped"]["older_than_30_days"], 1)

    def test_exactly_30_days_is_kept_and_marked_older(self):
        _, out, _ = screen({"onlinejobsph": [ojph(1, posted="2026-11-18T00:00:00.000Z")]})
        self.assertEqual(out["read"][0]["marks"], ["⚠ Older than 14 days – confirm it's still open"])

    def test_inside_the_window_has_no_mark(self):
        _, out, _ = screen({"onlinejobsph": [ojph(1, posted="2026-12-04T00:00:00.000Z")]})
        self.assertEqual(out["read"][0]["marks"], [])

    def test_no_date_is_kept_and_marked(self):
        _, out, _ = screen({"onlinejobsph": [ojph(1, posted=None)]})
        self.assertEqual(out["read"][0]["marks"], ["⚠ Date unknown"])



class Titles(unittest.TestCase):
    def run_titles(self, *names):
        items = [ojph(i, title=t) for i, t in enumerate(names)]
        return screen({"onlinejobsph": items}, (), "--skip-titles", "intern, tester, data entry")

    def test_a_skipped_word_drops_the_title(self):
        _, out, _ = self.run_titles("Marketing Intern", "QA TESTER")
        self.assertEqual(titles(out), [])
        self.assertEqual(out["dropped"]["skipped_title"], 2)

    def test_part_of_a_longer_word_is_kept(self):
        _, out, _ = self.run_titles("Internal Quality Auditor", "International CX Analyst")
        self.assertEqual(titles(out), ["Internal Quality Auditor", "International CX Analyst"])

    def test_plurals_count(self):
        _, out, _ = self.run_titles("Testers Needed", "Interns Wanted")
        self.assertEqual(titles(out), [])

    def test_a_skipped_phrase_matches_as_a_phrase(self):
        _, out, _ = self.run_titles("Data Entry Specialist", "Entry-level Data Analyst")
        self.assertEqual(titles(out), ["Entry-level Data Analyst"])



def paid(low, high, cur, period, hours=None):
    return {"salaryMin": low, "salaryMax": high, "salaryCurrency": cur, "salaryPeriod": period,
            "hoursPerWeek": hours}


class Pay(unittest.TestCase):
    def run_pay(self, **pay):
        return screen({"onlinejobsph": [ojph(1, **pay)]})

    def test_hourly_usd_is_converted_with_the_rate_and_40_hours(self):
        _, out, _ = self.run_pay(**paid(5, None, "USD", "hour"))  # 5 x 40 x 52 / 12 x 60
        self.assertEqual(out["read"][0]["pay_month_top"], 52000)

    def test_a_range_is_judged_by_its_top(self):
        _, out, _ = self.run_pay(**paid(3, 4, "USD", "hour"))  # top 41,600
        self.assertEqual(out["read"], [])
        self.assertEqual(out["dropped"]["pay_below_minimum"], 1)

    def test_the_postings_hours_per_week_are_used(self):
        _, out, _ = self.run_pay(**paid(4, None, "USD", "hour", hours=50))
        self.assertEqual(out["read"][0]["pay_month_top"], 52000)

    def test_monthly_pay_in_the_minimums_currency_needs_no_rate(self):
        _, kept, _ = self.run_pay(**paid(40000, 60000, "PHP", "month"))
        _, low, _ = self.run_pay(**paid(30000, None, "PHP", "month"))
        self.assertEqual(kept["read"][0]["pay_month_top"], 60000)
        self.assertEqual(low["dropped"]["pay_below_minimum"], 1)

    def test_doubtful_pay_is_kept(self):
        for pay in (paid(900, None, "AUD", "month"), paid(5, None, "USD", "task"), paid(None, None, None, None)):
            with self.subTest(pay=pay):
                _, out, _ = self.run_pay(**pay)
                self.assertEqual(len(out["read"]), 1)
                self.assertIsNone(out["read"][0]["pay_month_top"])



class Setup(unittest.TestCase):
    def run_desc(self, description, *options, title="Quality Analyst"):
        return screen({"onlinejobsph": [ojph(1, title=title, description=description)]}, (), *options)

    def test_stated_onsite_with_no_remote_is_dropped(self):
        for text in ("Work setup: Onsite in Pasig.", "This role is fully onsite.", "Work Location: In person"):
            with self.subTest(text=text):
                _, out, _ = self.run_desc(text)
                self.assertEqual(out["dropped"].get("onsite"), 1)

    def test_remote_and_onsite_together_is_kept_and_marked(self):
        _, out, _ = self.run_desc("Work setup: Fully onsite", title="Quality Analyst (Remote, Philippines)")
        self.assertEqual(out["read"][0]["marks"], ["⚠ Work setup unclear – posting says both remote and onsite"])

    def test_hybrid_outside_the_allowed_places_is_dropped(self):
        _, out, _ = self.run_desc("Hybrid setup, 3 days a week at our Makati office.", "--hybrid-ok", "Taguig")
        self.assertEqual(out["dropped"].get("hybrid_elsewhere"), 1)

    def test_hybrid_in_an_allowed_place_is_kept(self):
        _, out, _ = self.run_desc("Hybrid setup, 3 days a week at our Makati office.", "--hybrid-ok", "Makati, Taguig")
        self.assertEqual(len(out["read"]), 1)

    def test_no_statement_is_kept_without_a_mark(self):
        _, out, _ = self.run_desc("Audit chats against our scorecard.")
        self.assertEqual(out["read"][0]["marks"], [])


class DontClaim(unittest.TestCase):
    def test_a_named_tool_is_marked_not_dropped(self):
        _, out, _ = screen({"onlinejobsph": [ojph(1, description="Remote. Power BI required; SQL a plus.")]},
                           (), "--dont-claim", "Power BI, SQL, Tableau")
        self.assertEqual(out["read"][0]["marks"], ["Names Power BI", "Names SQL"])

    def test_part_of_a_word_is_not_a_tool(self):
        _, out, _ = screen({"onlinejobsph": [ojph(1, description="Remote. Uses NoSQL stores.")]},
                           (), "--dont-claim", "SQL")
        self.assertEqual(out["read"][0]["marks"], [])



HIMALAYAS = {"source_url": "https://himalayas.app/companies/acme/jobs/qa-analyst", "title": "QA Analyst",
             "company_name": "Acme", "posted_at": "2026-12-10T08:00:00.000Z", "location": "Philippines",
             "work_mode": "remote", "salary_min": 50000, "salary_max": 50000, "currency": "PHP",
             "salary_period": "year", "description": "<p>Audit chats.</p><p>Starts at PHP 50,000 per month.</p>"}
LINKEDIN = {"url": "https://ph.linkedin.com/jobs/view/quality-analyst-at-acme-1", "title": "Quality Analyst",
            "companyName": "Acme", "postedDate": "2026-12-12T00:00:00.000Z", "location": "Philippines",
            "salary": "", "description": "Quality Analyst (Remote). Score calls and chats."}
INDEED = {"title": {"text": "Quality Assurance Analyst"}, "company": {"name": "Acme"},
          "urls": {"indeed": "https://ph.indeed.com/viewjob?jk=abc123"}, "dates": {"posted": "2026-12-11"},
          "location": {"formatted": "Taguig"}, "workArrangement": {"isRemote": True, "locationType": None},
          "salary": {"min": 39000, "max": 91000, "currency": "PHP", "period": "monthly", "text": "PHP 39,000 - PHP 91,000 a month"},
          "description": {"text": "Monitor calls. Work from home."}}


class Boards(unittest.TestCase):
    def test_each_board_maps_to_the_standard_fields(self):
        _, out, log = screen({"himalayas": [HIMALAYAS], "linkedin": [LINKEDIN], "indeed": [INDEED]})
        got = {i["board"]: i for i in out["read"]}
        self.assertEqual(sorted(got), ["himalayas", "indeed", "linkedin"], log)
        self.assertEqual((got["himalayas"]["company"], got["himalayas"]["posted"]), ("Acme", "2026-12-10"))
        self.assertEqual(got["himalayas"]["description"], "Audit chats.  Starts at PHP 50,000 per month.")
        self.assertEqual((got["linkedin"]["link"], got["linkedin"]["location"]),
                         ("https://ph.linkedin.com/jobs/view/quality-analyst-at-acme-1", "Philippines"))
        self.assertEqual((got["indeed"]["title"], got["indeed"]["posted"], got["indeed"]["location"]),
                         ("Quality Assurance Analyst", "2026-12-11", "Taguig"))

    def test_indeed_monthly_pay_is_read(self):
        _, out, _ = screen({"indeed": [INDEED]})
        self.assertEqual(out["read"][0]["pay_month_top"], 91000)

    def test_himalayas_pay_never_drops_a_result(self):
        _, out, _ = screen({"himalayas": [HIMALAYAS]})
        self.assertEqual(len(out["read"]), 1)
        self.assertIsNone(out["read"][0]["pay_month_top"])

    def test_indeed_in_person_without_remote_is_dropped(self):
        onsite = dict(INDEED, workArrangement={"isRemote": False}, description={"text": "Work Location: In person"})
        _, out, _ = screen({"indeed": [onsite]})
        self.assertEqual(out["dropped"].get("onsite"), 1)

    def test_an_unknown_board_stops_with_a_message(self):
        code, _, log = screen({"jobstreet": [LINKEDIN]})
        self.assertNotEqual(code, 0)
        self.assertIn("jobstreet", log)



def linkedin(n, location, description, title="Quality Analyst"):
    return dict(LINKEDIN, url=f"https://ph.linkedin.com/jobs/view/qa-{n}", location=location,
                description=description, title=title)


class OfficeCity(unittest.TestCase):
    OPTS = ("--country", "Philippines", "--hybrid-ok", "Makati")

    def test_no_remote_word_and_an_office_city_is_dropped(self):
        _, out, _ = screen({"linkedin": [linkedin(1, "Pasig, National Capital Region, Philippines",
                                                  "Score calls against the scorecard.")]}, (), *self.OPTS)
        self.assertEqual(out["dropped"].get("not_remote"), 1)

    def test_kept_when_remote_is_said_the_location_is_only_the_country_or_a_hybrid_place(self):
        items = [linkedin(1, "Pasig, National Capital Region, Philippines", "Fully remote team."),
                 linkedin(2, "Philippines", "Score calls."),
                 linkedin(3, "Makati, National Capital Region, Philippines", "Score calls."),
                 linkedin(4, None, "Score calls.")]
        _, out, _ = screen({"linkedin": items}, (), *self.OPTS)
        self.assertEqual(len(out["read"]), 4)


class GluedText(unittest.TestCase):
    def test_glued_setup_phrases_still_count(self):
        items = [linkedin(1, "Philippines", "Requirements listed.Work setupFully onsite"),
                 linkedin(2, "Philippines", "Location: Cebu, PhilippinesWork setup & shift: Onsite | Night shift")]
        _, out, _ = screen({"linkedin": items})
        self.assertEqual(out["dropped"].get("onsite"), 2)

    def test_glued_onsite_with_remote_in_the_title_is_unclear(self):
        item = linkedin(1, "Philippines", "Quality Analyst (Remote, Philipines)Role summary.Work setupFully onsite")
        _, out, _ = screen({"linkedin": [item]})
        self.assertEqual(out["read"][0]["marks"], ["⚠ Work setup unclear – posting says both remote and onsite"])


if __name__ == "__main__":
    unittest.main()
