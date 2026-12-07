import importlib.util
from pathlib import Path
import unittest

MODULE_PATH = Path(__file__).resolve().parents[2] / "app" / "data" / "puzzle_bank_expanded.py"
SPEC = importlib.util.spec_from_file_location("wordverse_expanded_bank", MODULE_PATH)
BANK_MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BANK_MODULE)


class ExpandedPuzzleBankTests(unittest.TestCase):
    def test_exactly_ten_thousand_records(self):
        self.assertEqual(len(BANK_MODULE.DEFAULT_BANK), 10_000)

    def test_each_mode_has_one_thousand_records(self):
        modes = BANK_MODULE.puzzle_bank_statistics()["modes"]
        self.assertEqual(len(modes), 10)
        self.assertTrue(all(count == 1_000 for count in modes.values()))

    def test_every_record_has_four_unique_options_and_answer(self):
        for puzzle in BANK_MODULE.DEFAULT_BANK:
            self.assertEqual(len(puzzle["options"]), 4)
            self.assertEqual(len(set(puzzle["options"])), 4)
            self.assertIn(puzzle["answer"], puzzle["options"])

    def test_daily_set_is_reproducible(self):
        first = BANK_MODULE.choose_daily_puzzles("2026-12-07", 20)
        second = BANK_MODULE.choose_daily_puzzles("2026-12-07", 20)
        self.assertEqual([p["id"] for p in first], [p["id"] for p in second])

    def test_filter_by_mode_and_difficulty(self):
        result = BANK_MODULE.get_puzzles(mode="definition", difficulty=1)
        self.assertTrue(result)
        self.assertTrue(all(p["mode"] == "definition" and p["difficulty"] == 1 for p in result))

    def test_unknown_identifier(self):
        self.assertIsNone(BANK_MODULE.get_puzzle("not-a-real-puzzle"))


if __name__ == "__main__":
    unittest.main()
