"""SKILL.md is loaded with argument substitution in some harnesses, so it must not contain $<n>."""
import os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SkillText(unittest.TestCase):
    def test_no_argument_placeholders(self):
        # Claude Code replaces $0, $1, ... (and $ARGUMENTS) with the invocation's words,
        # so "$1 maximum" became "test maximum" in a live run. Write amounts as "1 USD".
        text = open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()
        found = re.findall(r"\$(?:\d+|ARGUMENTS)", text)
        self.assertEqual(found, [], "SKILL.md has argument placeholders: write amounts as '1 USD'")


if __name__ == "__main__":
    unittest.main()
