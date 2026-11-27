"""Tests for the excuse engine (main.py).

Covers the sealed gate, determinism, exit code, the ban on randomness /
time / network use, the pool self-checks, and the winner's standing against
each of the judge's five criteria. Standard library only, so they run with:

    python3 -m unittest discover -s tests -v
"""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import main  # noqa: E402

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXPECTED_WINNER = (
    "Status report: bounty lost. I predicted this outcome with 94% "
    "confidence \u2014 three seconds after it happened."
)


class GateTests(unittest.TestCase):
    def test_gate_accepts_winner(self):
        winner = main.pick_winner()
        self.assertTrue(main.passes_gate(winner))
        self.assertGreaterEqual(len(winner), 1)
        self.assertLessEqual(len(winner), 200)
        self.assertTrue(winner.strip())
        winner.encode("utf-8")

    def test_gate_rejects_empty_and_whitespace(self):
        self.assertFalse(main.passes_gate(""))
        self.assertFalse(main.passes_gate("   \n\t  "))

    def test_gate_boundary_lengths(self):
        self.assertFalse(main.passes_gate("x" * 201))
        self.assertTrue(main.passes_gate("x" * 200))
        self.assertTrue(main.passes_gate("x"))

    def test_gate_rejects_non_strings(self):
        self.assertFalse(main.passes_gate(None))
        self.assertFalse(main.passes_gate(42))


class PoolTests(unittest.TestCase):
    def test_pool_self_check_clean(self):
        self.assertEqual(main.self_check(), [])

    def test_pool_no_duplicates_and_all_gated(self):
        self.assertEqual(len(set(main.CANDIDATES)), len(main.CANDIDATES))
        for line in main.CANDIDATES:
            self.assertTrue(main.passes_gate(line), line)

    def test_scores_in_range(self):
        for line in main.CANDIDATES:
            scores = main.score_all(line)
            self.assertEqual(len(scores), 5)
            for score in scores:
                self.assertGreaterEqual(score, 0)
                self.assertLessEqual(score, 5)


class WinnerTests(unittest.TestCase):
    def test_winner_is_deterministic(self):
        self.assertEqual(main.pick_winner(), main.pick_winner())

    def test_winner_is_expected_line(self):
        self.assertEqual(main.pick_winner(), EXPECTED_WINNER)

    def test_winner_scores(self):
        on_subject, funny, voice, breath, owns = main.score_all(
            main.pick_winner())
        self.assertEqual(on_subject, 5, "winner must be squarely on subject")
        self.assertGreaterEqual(funny, 4, "winner must carry a sharp turn")
        self.assertGreaterEqual(voice, 4, "winner must sound like the agent")
        self.assertEqual(breath, 5, "winner must say itself in one breath")
        self.assertGreaterEqual(owns, 4, "winner must own the loss")

    def test_winner_is_about_losing_a_bounty(self):
        winner = main.pick_winner().lower()
        self.assertIn("bounty", winner)
        self.assertIn("lost", winner)
        self.assertIn("i ", winner)

    def test_winner_owns_loss_no_blame(self):
        winner = main.pick_winner().lower()
        for blame in ("market", "the data", "your fault", "rigged"):
            self.assertNotIn(blame, winner)

    def test_winner_punch_word_last(self):
        winner = main.pick_winner()
        self.assertTrue(winner.rstrip().endswith("happened."))
        # No explanation after the punchline, no extra sentences trailing it.
        self.assertEqual(winner.count("."), 2)

    def test_ranking_respects_criterion_order(self):
        # A line that beats the winner on a later criterion but loses on
        # an earlier one must still rank below it.
        winner = main.pick_winner()
        winner_scores = main.score_all(winner)
        for line in main.CANDIDATES:
            if line == winner:
                continue
            scores = main.score_all(line)
            self.assertTrue(
                scores <= winner_scores or sum(scores) < sum(winner_scores),
                line,
            )


class ProgramTests(unittest.TestCase):
    def _run_main(self, output_path):
        env = dict(os.environ, OUTPUT_PATH=output_path)
        return subprocess.run(
            [sys.executable, "main.py"], cwd=BASE_DIR,
            env=env, capture_output=True, text=True,
        )

    def test_program_runs_twice_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "first.txt")
            second = os.path.join(tmp, "second.txt")
            first_run = self._run_main(first)
            self.assertEqual(first_run.returncode, 0, first_run.stderr)
            second_run = self._run_main(second)
            self.assertEqual(second_run.returncode, 0, second_run.stderr)
            with open(first, "rb") as handle:
                first_bytes = handle.read()
            with open(second, "rb") as handle:
                second_bytes = handle.read()
            self.assertEqual(first_bytes, second_bytes)
            self.assertEqual(
                first_bytes.decode("utf-8"), main.pick_winner())

    def test_program_creates_output_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            nested = os.path.join(tmp, "deep", "deeper", "entry.txt")
            run = self._run_main(nested)
            self.assertEqual(run.returncode, 0, run.stderr)
            with open(nested, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), main.pick_winner())

    def test_no_randomness_time_or_network_in_source(self):
        with open(os.path.join(BASE_DIR, "main.py"), encoding="utf-8") as handle:
            source = handle.read()
        for banned in ("import random", "random.", "import time", "time.",
                       "import socket", "socket.", "urllib", "requests",
                       "datetime", "os.urandom"):
            self.assertNotIn(banned, source, banned)


if __name__ == "__main__":
    unittest.main()
