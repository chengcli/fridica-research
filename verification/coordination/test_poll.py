"""Check the policy matrix and reject incomplete or unrelated counterexamples."""

import unittest

from check_service import poll_cases, poll_cycle

LOOP = r"""State 1: <Initial predicate>
/\ pending = {"A", "B"}
State 2: <Start line 10>
/\ pending = {"A", "B"}
State 3: <Interrupt line 12>
/\ pending = {"A", "B"}
Back to state 1: <Recover line 14>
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
