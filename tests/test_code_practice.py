from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_code_practice  # noqa: E402


class CodePracticeTests(unittest.TestCase):
    def test_the_exercises_on_the_site_are_up_to_date(self) -> None:
        # render() also runs every program and checks every answer.
        self.assertEqual(
            make_code_practice.OUTPUT.read_text(encoding="utf-8"),
            make_code_practice.render(),
            "Run: uv run python scripts/make_code_practice.py",
        )

    def test_a_run_notes_what_every_line_changes_and_says(self) -> None:
        steps = make_code_practice.run_trace('n = 1\nfor i in range(2):\n    n = n + i\nmc.chat("n", n)')
        self.assertEqual([step["line"] for step in steps], [1, 2, 3, 2, 3, 2, 4])
        self.assertEqual(steps[1]["sets"], {"i": "0"})
        self.assertEqual(steps[2]["sets"], {})  # 1 + 0 is still 1
        self.assertEqual(steps[4]["sets"], {"n": "2"})
        self.assertEqual(steps[-1]["says"], ["n 2"])


if __name__ == "__main__":
    unittest.main()
