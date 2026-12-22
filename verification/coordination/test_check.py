"""Offline tests for the FollowUp guard controls."""

import subprocess
import unittest
from unittest.mock import patch

from check import GUARDS, HERE, check, verify

COUNTEREXAMPLE = r"""Error: Invariant NoSilentLoss is violated.
Error: The behavior up to this point is:
State 1: <Initial predicate>
/\ retired = FALSE
State 2: <ClaimDone line 20>
/\ retired = TRUE
10 states generated, 5 distinct states found, 3 states left on queue.
Finished in 01s at (now)
"""


class ControlsTest(unittest.TestCase):
    @patch("check.run")
    def test_wrong_jar_never_runs(self, run):
        with self.assertRaisesRegex(ValueError, "pinned"):
            check(HERE / "FollowUp.cfg")
        run.assert_not_called()

    @patch("check.pinned_jar")
    @patch("check.verify")
    @patch("check.run")
    def test_each_control_removes_one_guard(self, run, verify_result, pinned_jar):
        self.assertEqual(set(check("test.jar")), {"protected", *GUARDS})
        base = (HERE / "FollowUp.cfg").read_text()
        self.assertEqual(run.call_args_list[0].args[-1], base)
        self.assertEqual(run.call_count, 4)
        for i, (guard, invariant) in enumerate(GUARDS.items(), 1):
            self.assertEqual(run.call_args_list[i].args[-1], base.replace(f"{guard} = TRUE", f"{guard} = FALSE"))
            self.assertEqual(verify_result.call_args_list[i].args[-1], invariant)

    def test_named_violation_requires_a_complete_counterexample(self):
        result = subprocess.CompletedProcess([], 12, COUNTEREXAMPLE)
        self.assertEqual(verify(result, "NoSilentLoss")["actions"], ["ClaimDone"])
        for code, output in [
            (13, COUNTEREXAMPLE),
            (12, COUNTEREXAMPLE.replace("NoSilentLoss", "CurrentEvidence")),
            (12, COUNTEREXAMPLE.replace("State 2:", "State 3:")),
            (12, COUNTEREXAMPLE.replace("Finished", "Timeout")),
        ]:
            with self.assertRaises(ValueError):
                verify(subprocess.CompletedProcess([], code, output), "NoSilentLoss")
