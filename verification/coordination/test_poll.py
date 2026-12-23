"""Check the policy matrix and reject incomplete or unrelated counterexamples."""

import unittest

from check_service import poll_cases, poll_cycle

LOOP = r"""State 1: <Initial predicate>
/\ pending = {"A", "B"}
/\ phase = "idle"
/\ cursor = "A"
State 2: <Start line 10>
/\ pending = {"A", "B"}
/\ phase = "busy"
/\ cursor = "A"
State 3: <Interrupt line 12>
/\ pending = {"A", "B"}
/\ phase = "down"
/\ cursor = "A"
Back to state 1: <Recover line 14>
"""


RESET_LOOP = LOOP.split("State 3:")[0] + r"""State 3: <Commit line 16>
/\ pending = {"B"}
/\ phase = "idle"
/\ cursor = "B"
State 4: <Reset line 15>
/\ pending = {"B"}
/\ phase = "idle"
/\ cursor = "A"
Back to state 1: <Enroll line 9>
"""


class PollTest(unittest.TestCase):
    def test_matrix(self):
        cases = list(poll_cases())
        self.assertEqual(len({cfg for _, _, cfg, _ in cases}), 9)
        failures = {(r, p) for r, p, _, fail in cases if fail}
        self.assertEqual(failures, {
            ("none", "weak"), ("finite", "weak"), ("unrestricted", "weak"),
            ("unrestricted", "strong_commit"), ("unrestricted", "finite_interruptions"),
        })

    def test_recovery_edge_and_persistent_duty(self):
        self.assertEqual(poll_cycle(LOOP, "none", "weak")["cycle"], ["Start", "Interrupt", "Recover"])
        for bad in (LOOP.replace("Recover", "Reset"), LOOP.replace("Start", "Recover"), LOOP.replace('"B"', '"A"', 1),
                    LOOP.split("Back")[0], LOOP.replace("Back to state 1", "Back to state 2")):
            with self.assertRaises(ValueError):
                poll_cycle(bad, "none", "weak")
        with self.assertRaises(ValueError):
            poll_cycle(LOOP, "finite", "strong_commit")

    def test_reset_cycle_and_corrupted_observations(self):
        report = poll_cycle(RESET_LOOP, "unrestricted", "strong_commit")
        self.assertEqual(report["cycle"], ["Start", "Commit", "Reset", "Enroll"])
        for before, after in [('cursor = "B"', 'cursor = "A"'), ('"busy"', '"down"'), ('{"B"}', '{"A", "B"}')]:
            with self.assertRaisesRegex(ValueError, "states disagree"):
                poll_cycle(RESET_LOOP.replace(before, after), "unrestricted", "strong_commit")
        with self.assertRaisesRegex(ValueError, "infinitely many resets"):
            poll_cycle(RESET_LOOP, "finite", "weak")
        with self.assertRaisesRegex(ValueError, "infinitely many interruptions"):
            poll_cycle(LOOP, "none", "finite_interruptions")
