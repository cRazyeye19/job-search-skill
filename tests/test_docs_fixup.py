"""docs_fixup.py, tested through its command line on a small Docs documents.get JSON."""
import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "docs_fixup.py")
MARGINS = {k: {"magnitude": v, "unit": "PT"} for k, v in
           (("marginTop", 36), ("marginBottom", 36), ("marginLeft", 43), ("marginRight", 43))}


def run(start, end, bold=None, font="Arial"):
    style = {"weightedFontFamily": {"fontFamily": font, "weight": 400}}
    if bold is not None:
        style["bold"] = bold
    return {"startIndex": start, "endIndex": end, "textRun": {"content": "x" * (end - start), "textStyle": style}}


def fixup(*paragraphs):
    """Run docs_fixup.py on a doc whose body holds the given paragraphs (lists of runs); return its requests."""
    doc = {"documentId": "doc1", "revisionId": "rev1", "tabs": [{
        "tabProperties": {"tabId": "t.0"},
        "documentTab": {"documentStyle": MARGINS, "body": {"content": [
            {"paragraph": {"elements": els, "paragraphStyle": {"namedStyleType": "NORMAL_TEXT"}}}
            for els in paragraphs]}}}]}
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "doc.json")
        json.dump(doc, open(path, "w"))
        r = subprocess.run([sys.executable, SCRIPT, path], capture_output=True, text=True)
        return json.loads(r.stdout)["requests"] if r.stdout.strip() else []


def ranges(requests):
    return [(q["updateTextStyle"]["range"]["startIndex"], q["updateTextStyle"]["range"]["endIndex"],
             q["updateTextStyle"]["textStyle"]["bold"]) for q in requests if "updateTextStyle" in q]


class FontBatch(unittest.TestCase):
    def test_adjacent_runs_with_the_same_bold_become_one_request(self):
        reqs = fixup([run(1, 5, bold=True), run(5, 9, bold=True)], [run(9, 15, bold=True)])
        self.assertEqual(ranges(reqs), [(1, 15, True)])

    def test_a_change_in_bold_splits_the_range(self):
        reqs = fixup([run(1, 5, bold=True), run(5, 9, bold=False), run(9, 12, bold=False)])
        self.assertEqual(ranges(reqs), [(1, 5, True), (5, 12, False)])

    def test_runs_already_in_the_font_break_the_range(self):
        reqs = fixup([run(1, 5, bold=False), run(5, 9, bold=False, font="Roboto"), run(9, 12, bold=False)])
        self.assertEqual(ranges(reqs), [(1, 5, False), (9, 12, False)])


if __name__ == "__main__":
    unittest.main()
