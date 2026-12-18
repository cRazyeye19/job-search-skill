"""check_variant.py, tested through its command line on copies of the fictional sample profile."""
import json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "examples", "sample-profile")
SCRIPT = os.path.join(ROOT, "scripts", "check_variant.py")


def check(variants, *args, posting=None):
    """Run check_variant.py on the sample resume with the given variants; return (exit code, stdout).

    With posting text, it is written to a file and passed as --posting."""
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(os.path.join(SAMPLE, "resume.json"), d)
        with open(os.path.join(d, "variants.json"), "w", encoding="utf-8") as f:
            json.dump(variants, f)
        if posting is not None:
            path = os.path.join(d, "posting.txt")
            open(path, "w", encoding="utf-8").write(posting)
            args = (*args, "--posting", path)
        r = subprocess.run([sys.executable, SCRIPT, d, *args], capture_output=True, text=True)
        return r.returncode, r.stdout


class CheckVariant(unittest.TestCase):
    def test_unknown_bullet_id_is_a_violation(self):
        code, out = check({"Acme": {"bullet_text": {"nope": "Audit chats weekly."}}})
        self.assertEqual(code, 1)
        self.assertIn("Acme: bullet_text:", out)
        self.assertIn("nope", out)

    def test_number_not_in_the_original_bullet_is_a_violation(self):
        code, out = check({"Acme": {"bullet_text": {
            "calib": "Lead weekly calibration sessions, cutting scoring disagreements **by 50%**."}}})
        self.assertEqual(code, 1)
        self.assertIn("Acme: bullet_text: calib:", out)
        self.assertIn("50", out)

    def test_rewording_that_keeps_the_numbers_passes(self):
        code, out = check({"Acme": {"bullet_text": {
            "audit": "Review **30+ chat and voice interactions weekly** against client scorecards and SLAs."}}})
        self.assertEqual(code, 0, out)
        self.assertIn("ok: Acme", out)

    def test_summary_number_missing_from_the_resume_is_a_violation(self):
        code, out = check({"Acme": {"summary": "QA analyst with **8 years** in contact centers."}})
        self.assertEqual(code, 1)
        self.assertIn("Acme: summary:", out)
        self.assertIn("8", out)

    def test_capitalized_term_not_on_the_resume_is_a_violation(self):
        code, out = check({"Acme": {"bullet_text": {
            "audit": "Audit **30+ voice and chat interactions weekly** in Genesys against client scorecards."}}})
        self.assertEqual(code, 1)
        self.assertIn("Acme: bullet_text: audit:", out)
        self.assertIn("Genesys", out)

    def test_acronym_not_on_the_resume_is_a_violation(self):
        code, out = check({"Acme": {"headline": "QA Analyst | SQL Reporting"}})
        self.assertEqual(code, 1)
        self.assertIn("Acme: headline:", out)
        self.assertIn("SQL", out)

    def test_capitalized_terms_from_the_resume_pass_in_any_case(self):
        code, out = check({"Acme": {
            "headline": "Quality Analyst | Contact Center QA, Calibration & Coaching",
            "summary": "Quality Assurance Analyst who audits Interactions in Zendesk and Salesforce."}})
        self.assertEqual(code, 0, out)

    def test_confirm_marker_anywhere_is_a_violation(self):
        code, out = check({"Acme": {
            "skills_prepend": [{"label": "Quality", "items": "Calibration [CONFIRM]"}]}})
        self.assertEqual(code, 1)
        self.assertIn("Acme: skills_prepend:", out)
        self.assertIn("[CONFIRM]", out)

    def test_skill_with_a_word_not_on_the_resume_is_a_violation(self):
        code, out = check({"Acme": {
            "skills_prepend": [{"label": "QA", "items": "Interaction Audits, Scorecard Design"}]}})
        self.assertEqual(code, 1)
        self.assertIn("Acme: skills_prepend: Scorecard Design", out)
        self.assertNotIn("Interaction Audits", out)

    def test_replaced_skills_list_is_checked_too(self):
        code, out = check({"Acme": {"skills": [{"label": "Tools", "items": "Zendesk, Tableau"}]}})
        self.assertEqual(code, 1)
        self.assertIn("Acme: skills: Tableau", out)

    def test_sample_profile_variants_pass(self):
        r = subprocess.run([sys.executable, SCRIPT, SAMPLE], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)



POSTING = "Identify recurring errors and process gaps. Track findings that matter in the CRM."
CALIB_ECHO = {"Acme": {"bullet_text": {
    "calib": "Run weekly calibration sessions with team leads, cutting recurring scoring disagreements **by half**."}}}


class PostingEcho(unittest.TestCase):
    def test_word_from_the_posting_not_on_the_resume_is_a_violation(self):
        code, out = check(CALIB_ECHO, posting=POSTING)
        self.assertEqual(code, 1)
        self.assertIn("Acme: bullet_text: calib:", out)
        self.assertIn("recurring", out)

    def test_same_wording_passes_without_a_posting(self):
        code, out = check(CALIB_ECHO)
        self.assertEqual(code, 0, out)

    def test_posting_word_that_is_also_on_the_resume_passes(self):
        code, out = check({"Acme": {"summary": "Quality Assurance Analyst who runs calibration on quality trends in Zendesk."}},
                          posting="We need someone who runs calibration on quality trends in Zendesk.")
        self.assertEqual(code, 0, out)

    def test_common_words_are_not_echoes(self):
        code, out = check({"Acme": {"summary": "Quality Assurance Analyst with audits that matter to clients."}},
                          posting=POSTING)
        flagged = out.split("posting words not on the resume:")[-1]
        self.assertNotIn("that", flagged)
        self.assertIn("matter", flagged)


if __name__ == "__main__":
    unittest.main()
