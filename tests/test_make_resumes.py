"""make_resumes.py, tested through its command line on copies of the fictional sample profile."""
import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "examples", "sample-profile")
SCRIPT = os.path.join(ROOT, "scripts", "make_resumes.py")


def build(change=None):
    """Build BASE from the sample resume, after change(resume) if given; return (exit code, html, stderr)."""
    resume = json.load(open(os.path.join(SAMPLE, "resume.json"), encoding="utf-8"))
    if change:
        change(resume)
    with tempfile.TemporaryDirectory() as d:
        json.dump(resume, open(os.path.join(d, "resume.json"), "w", encoding="utf-8"))
        r = subprocess.run([sys.executable, SCRIPT, d, "--out", d, "--only", "BASE"],
                           capture_output=True, text=True)
        path = os.path.join(d, "BASE.html")
        html = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        return r.returncode, html, r.stderr


def set_first_role_dates(dates):
    def change(resume):
        resume["employers"][0]["roles"][0]["dates"] = dates
    return change


class Layout(unittest.TestCase):
    def test_resume_has_no_tables(self):
        code, html, err = build()
        self.assertEqual(code, 0, err)
        self.assertNotIn("<table", html)

    def test_role_line_is_bold_title_then_dates(self):
        _, html, _ = build()
        self.assertIn("<b>Quality Assurance Analyst</b> | 03/2022 - Present", html)

    def test_education_line_is_degree_then_place_and_dates(self):
        _, html, _ = build()
        self.assertIn("Bachelor of Science in Psychology | Philippines • 2015 - 2019", html)


class Dates(unittest.TestCase):
    def test_accepted_forms_build(self):
        for dates in ("03/2022 - Present", "Mar 2022 – Dec 2024", "March 2022 - 12/2024"):
            with self.subTest(dates=dates):
                code, _, err = build(set_first_role_dates(dates))
                self.assertEqual(code, 0, err)

    def test_missing_start_or_end_stops_the_build(self):
        for dates in ("2022", "", "03/2022 -", "- Present", "03/2022 Present"):
            with self.subTest(dates=dates):
                code, _, err = build(set_first_role_dates(dates))
                self.assertNotEqual(code, 0)
                self.assertIn("Quality Assurance Analyst", err)


if __name__ == "__main__":
    unittest.main()
