"""Offline tests for the two-duty controls and lasso replay."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from check_service import (
    F, HERE, TRANSIENT, X, Y, cases, check, check_rust, check_window, compare_windows, direct_replay,
    dropped_samples, extension_fixture, outcome, reset_fairness_cases, starvation, successors,
    verify_parked, window_verdict,
)


RESET = r"""Error: Temporal properties were violated.
Error: The following behavior constitutes a counter-example:
State 1: <Initial predicate>
/\ pending = {"A", "B"}
/\ cursor = "A"
State 2: <Serve line 17>
/\ pending = {"B"}
/\ cursor = "B"
State 3: <Restart line 27>
/\ pending = {"B"}
/\ cursor = "A"
State 4: <ReenrollA line 12>
/\ pending = {"A", "B"}
/\ cursor = "A"
Back to state 2: <Serve line 17>
Finished checking temporal properties in 00s
19 states generated, 8 distinct states found, 0 states left on queue.
Finished in 00s at (2026-12-21 12:21:03)
"""


class ServiceTest(unittest.TestCase):
    def test_reset_fairness_changes_only_b_obligation(self):
        model = (HERE / "DutyService.tla").read_text()
        base = (HERE / "DutyService.cfg").read_text()
        weak, strong = reset_fairness_cases(model, base)
        cfg = base.replace("KeepCursor = TRUE", "KeepCursor = FALSE").replace("PerDuty = FALSE", "PerDuty = TRUE")
        self.assertEqual(weak, ("reset_per_duty", model, cfg, True))
        self.assertEqual(strong, ("reset_strong_b", model.replace("WF_vars(ServeB)", "SF_vars(ServeB)"), cfg, False))
        with self.assertRaises(ValueError):
            list(reset_fairness_cases(strong[1], base))

    def test_reset_can_disable_b_after_reenrollment(self):
        reordered = RESET.replace("Restart line 27", "ReenrollA line 12", 1).replace('pending = {"B"}\n/\\ cursor = "A"\nState 4: <ReenrollA line 12>', 'pending = {"A", "B"}\n/\\ cursor = "B"\nState 4: <Restart line 27>')
        result = outcome(subprocess.CompletedProcess([], 13, reordered), "reset_per_duty", True)
        self.assertEqual(result["cycle"], ["ReenrollA", "Restart", "Serve(A)"])
        with self.assertRaises(ValueError):
            outcome(subprocess.CompletedProcess([], 13, reordered), "per_duty", True)

    def test_extensions_explore_unfiltered_prefixes_and_pin_fairness(self):
        for module, action in (("DutyService", "Service"), ("FollowUp", "Sweep")):
            model = (HERE / f"{module}.tla").read_text()
            config = (HERE / f"{module}.cfg").read_text()
            fixture, cfg = extension_fixture(module, model, config)
            self.assertIn("INIT Init\nNEXT Next", cfg)
            self.assertIn("INVARIANT Drainable", cfg)
            self.assertNotIn("PROPERTY", cfg)
            self.assertNotIn("WF_vars", fixture)
            self.assertIn("ENABLED <<FairStep>>_vars", fixture)
            self.assertIn("Rank' < Rank", fixture)
            with self.assertRaises(ValueError):
                extension_fixture(module, model.replace(f"WF_vars({action})", "TRUE"), config)
        with self.assertRaises(ValueError):
            extension_fixture("DutyService", (HERE / "DutyService.tla").read_text().replace(r"Service == ServeA \/ ServeB", "Service == ServeA"), (HERE / "DutyService.cfg").read_text())

    def test_paired_fairness_and_restart_controls(self):
        base = (HERE / "DutyService.cfg").read_text()
        configs = {name: cfg for name, cfg, _ in cases(base)}
        self.assertEqual(configs["round_robin"], base)
        self.assertEqual(configs["reset_cursor"], base.replace("KeepCursor = TRUE", "KeepCursor = FALSE"))
        self.assertEqual(configs["global_only"], base.replace("RoundRobin = TRUE", "RoundRobin = FALSE"))
        self.assertEqual(configs["per_duty"], configs["global_only"].replace("PerDuty = FALSE", "PerDuty = TRUE"))
        with self.assertRaises(ValueError):
            list(cases(base + "\nPROPERTY Other\n"))

    def test_replays_the_closing_edge_and_rejects_non_starvation(self):
        result = outcome(subprocess.CompletedProcess([], 13, RESET), "reset_cursor", True)
        self.assertEqual(result["prefix"], ["Serve(A)"])
        self.assertEqual(result["cycle"], ["Restart", "ReenrollA", "Serve(A)"])
        for bad in [
            RESET.replace('{"B"}', "{}"),
            RESET.replace('cursor = "B"', 'cursor = "A"'),
            RESET.replace("Back to state 2", "Back to state 3"),
            RESET.replace("Back to state 2", "Back to state 5"),
            RESET.replace("Restart", "Serve"),
        ]:
            with self.assertRaises(ValueError):
                starvation(bad, True)
        with self.assertRaises(ValueError):
            starvation(RESET, False)

    def test_idle_guard_needs_the_named_invariant_and_an_idle_cursor(self):
        out = """Error: Invariant WorkConserving is violated.
Error: The behavior up to this point is:
"""
        rows = [
            ("Initial", '"A", "B"', "A"),
            ("Serve", '"B"', "B"),
            ("Serve", "", "A"),
            ("ReenrollA", '"A"', "A"),
            ("Serve", "", "B"),
            ("ReenrollA", '"A"', "B"),
        ]
        for i, (action, pending, cursor) in enumerate(rows, 1):
            out += f'State {i}: <{action}>\n/\\ pending = {{{pending}}}\n/\\ cursor = "{cursor}"\n'
        out += "13 states generated, 7 distinct states found, 0 states left on queue.\nFinished in 01s at (now)\n"
        result = verify_parked(subprocess.CompletedProcess([], 12, out))
        self.assertEqual(result["cursor"], "B")
        for bad in (out.replace("WorkConserving", "Other"), out.replace('cursor = "B"', 'cursor = "A"'), out.replace("State 6:", "State 7:"), out.replace("Finished", "Timeout")):
            with self.assertRaises(ValueError):
                verify_parked(subprocess.CompletedProcess([], 12, bad))

    def test_tool_errors_cannot_pass_as_liveness_violations(self):
        for code, text in [
            (12, RESET),
            (13, RESET.replace("Temporal properties were violated.", "Other error.")),
            (13, RESET.replace("0 states left", "1 states left")),
            (255, "TLC failed"),
        ]:
            with self.assertRaises(ValueError):
                outcome(subprocess.CompletedProcess([], code, text), "reset_cursor", True)


class ServiceTraceTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        (self.root / "tests").mkdir()
        for name in ("Cargo.toml", "Cargo.lock", "tests/duty_service.rs"):
            (self.root / name).touch()
        self.initial = {"pending": ["A", "B"], "cursor": "A"}
        self.first = {"pending": ["B"], "cursor": "B"}
        self.durable = [self.initial, self.first, self.first, dict(self.initial, cursor="B"), {"pending": ["A"], "cursor": "A"}]
        self.reset = [self.initial, self.first, dict(self.first, cursor="A"), self.initial, self.first]

    @staticmethod
    def capture(case, states):
        return "DUTY_TRACE " + json.dumps({"case": case, "states": states}) + "\n"

    @patch("check_service.subprocess.run")
    def test_missing_checkout_and_wrong_jar_do_not_run_cargo(self, cargo):
        with self.assertRaisesRegex(ValueError, "checkout"):
            check_rust("test.jar", self.root / "tests")
        with self.assertRaisesRegex(ValueError, "pinned"):
            check(HERE / "DutyService.cfg", self.root)
        cargo.assert_not_called()

    @patch("check_service.run")
    @patch("check_service.verify")
    @patch("check_service.subprocess.run")
    def test_external_checkout_replays_both_captures(self, cargo, verify, run):
        durable = self.capture("durable", self.durable)
        cargo.return_value = subprocess.CompletedProcess([], 0, durable + self.capture("reset", self.reset))
        verify.side_effect = [{"distinct": 5}, {"distinct": 2}]
        report = check_rust("test.jar", self.root)
        self.assertEqual(cargo.call_args.args[0], ["cargo", "test", "--locked", "--test", "duty_service", "--", "--nocapture"])
        self.assertEqual(cargo.call_args.kwargs["cwd"], self.root)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(report["durable"]["matched_prefix"], 5)
        self.assertIsNone(report["durable"]["mismatch"])
        self.assertEqual(report["reset"]["matched_prefix"], 2)
        self.assertEqual(report["reset"]["mismatch"], "Restart")

    @patch("check_service.run")
    @patch("check_service.verify")
    @patch("check_service.subprocess.run")
    def test_failed_ambiguous_or_changed_captures_fail_closed(self, cargo, verify, run):
        cargo.return_value = subprocess.CompletedProcess([], 1, "compile error")
        with self.assertRaisesRegex(RuntimeError, "capture failed"):
            check_rust("test.jar", self.root)
        run.assert_not_called()
        durable = self.capture("durable", self.durable)
        reset = self.capture("reset", self.reset)
        wrong = list(self.reset)
        wrong[2] = {"pending": [], "cursor": "A"}
        for traces, lengths in [
            ("", []),
            (durable, [5]),
            (durable + durable, [5]),
            ("DUTY_TRACE []\n", []),
            (self.capture("other", self.reset), []),
            (durable + reset, [4]),
            (durable + reset, [5, 3]),
            (durable + self.capture("reset", wrong), [5, 2]),
        ]:
            cargo.return_value = subprocess.CompletedProcess([], 0, traces)
            verify.side_effect = [{"distinct": n} for n in lengths]
            with self.assertRaises(ValueError):
                check_rust("test.jar", self.root)

    def test_snapshot_gaps_and_an_observed_drop_have_different_verdicts(self):
        # Cursor A still selects B when A has not re-enrolled.
        self.assertEqual(window_verdict(self.reset[1:3]), "continuous")
        self.assertEqual(window_verdict(self.reset[1:4]), "drop")
        self.assertEqual(window_verdict([self.first, None, self.first]), "unknown")
        self.assertEqual(window_verdict([None, self.initial, None]), "drop")
        self.assertEqual(window_verdict([None] * 3), "unknown")
        for invalid in ([], self.durable[4:], [dict(self.initial, cursor="X")]):
            with self.assertRaises(ValueError):
                window_verdict(invalid)

    @patch("check_service.run")
    @patch("check_service.verify")
    def test_matched_windows_check_full_paths_and_keep_rust_cases_distinct(self, verify, run):
        model = (HERE / "DutyService.tla").read_text()
        config = (HERE / "DutyService.cfg").read_text()
        verify.side_effect = [{"distinct": n} for n in (5, 5, 6, 6)]
        captures = {"durable": {"states": self.durable}, "reset": {"states": self.reset}}
        result = compare_windows("jar", model, config, captures)
        self.assertEqual([result[k]["labels"] for k in ("durable", "reset", "steady", "transient")],
                         ["TTT", "TTF", "TTTT", "TFTT"])
        for i, call in enumerate(run.call_args_list):
            self.assertIn("(ENABLED ServeB)", call.args[2])
            self.assertIn("INVARIANT BLabels", call.args[3])
            self.assertIn("KeepCursor = " + ("TRUE" if i == 0 else "FALSE"), call.args[3])
        for case in ("endpoints", "history_lost"):
            self.assertEqual(result[case], {"direct": "unknown", "compatible": ["continuous", "drop"],
                                            "ignoring_gaps": "continuous"})
        self.assertEqual(result["steady"]["retained_bit"], "continuous")
        self.assertEqual(result["transient"]["retained_bit"], "drop")
        self.assertEqual(result["pending_only"], "continuous")
        self.assertEqual(len(captures["reset"]["states"]), 5)

    @patch("check_service.run")
    @patch("check_service.verify")
    def test_eligibility_rejects_incomplete_replay_and_wrong_predeclared_labels(self, verify, run):
        model = (HERE / "DutyService.tla").read_text()
        config = (HERE / "DutyService.cfg").read_text()
        args = ("jar", model, config, self.durable[:2])
        with self.assertRaisesRegex(ValueError, "direct labels"):
            check_window(*args, ("Init", "Service"), 1, "F")
        with self.assertRaisesRegex(ValueError, "unknown service action"):
            check_window(*args, ("Init", "Invalid"), 1, "T")
        run.assert_not_called()
        verify.return_value = {"distinct": 1}
        with self.assertRaisesRegex(ValueError, "incomplete eligibility"):
            check_window(*args, ("Init", "Service"), 1, "T")

    def test_replay_is_finite_and_uses_durable_policy(self):
        from check_service import replay_module

        state = {"pending": ["A", "B"], "cursor": "A"}
        model = (HERE / "DutyService.tla").read_text()
        config = (HERE / "DutyService.cfg").read_text()
        tlaplus, cfg = replay_module(model, config, [state] * 5)
        self.assertIn("pc = 2 /\\ Restart", tlaplus)
        self.assertIn("KeepCursor = TRUE", cfg)
        self.assertNotIn("PROPERTY", cfg)
        for bad in ([], [state] * 4, [state] * 6, [state] * 4 + [None], [dict(state, cursor="C")] * 5, [dict(state, pending=["A", "A"])] * 5):
            with self.assertRaises(ValueError):
                replay_module(model, config, bad)


class DroppedSampleTest(unittest.TestCase):
    """The TLC replays run in check_service.py. These cases need no Java."""

    def test_direct_labels_miss_an_unmarked_gap(self):
        self.assertEqual(TRANSIENT[2:], (X, F, Y, X))
        self.assertEqual(window_verdict([X, F, Y, X]), "drop")
        self.assertEqual(window_verdict([X, None, Y, X]), "unknown")
        self.assertEqual(window_verdict([X, Y, X]), "continuous")
        self.assertEqual(window_verdict([X, X]), "continuous")

    def test_direct_transitions_reject_one_gap_and_accept_two(self):
        prefix = list(TRANSIENT[:3])
        complete = direct_replay(prefix + [F, Y, X], keep_cursor=False)
        self.assertEqual(complete, {"matched": 6, "actions": [["Service"], ["Restart"], ["ReenrollA"], ["Service"], ["Restart"]]})
        self.assertEqual(direct_replay(prefix + [Y, X], keep_cursor=False)["matched"], 3)
        both = direct_replay(prefix + [X], keep_cursor=False)
        self.assertEqual((both["matched"], both["actions"][-1]), (4, ["Restart"]))
        # The durable policy already rejects the cursor reset from Y to X.
        self.assertEqual(direct_replay(list(TRANSIENT), keep_cursor=True)["matched"], 2)
        for bad in ([], [X, F]):
            with self.assertRaises(ValueError):
                direct_replay(bad, keep_cursor=False)

    def test_direct_transitions_reproduce_the_tlc_exploration_counts(self):
        # TLC counts the initial state and every successor, including repeats.
        for keep_cursor, counts in ((True, (16, 7)), (False, (19, 8))):
            seen, queue, generated = [F], [F], 1
            while queue:
                for _, state in successors(queue.pop(), keep_cursor):
                    generated += 1
                    if state not in seen:
                        seen.append(state)
                        queue.append(state)
            self.assertEqual((generated, len(seen)), counts)

    @patch("check_service.run")
    @patch("check_service.verify")
    def test_replay_leaves_the_action_open_and_fails_closed(self, verify, run):
        model = (HERE / "DutyService.tla").read_text()
        config = (HERE / "DutyService.cfg").read_text()
        verify.side_effect = [{"distinct": n} for n in (6, 4, 3, 5)]
        report = dropped_samples("jar", model, config)
        self.assertEqual({k: (v["verdict"], v["legal"]) for k, v in report.items()},
                         {"complete": ("drop", True), "one_missing": ("continuous", False), "both_missing": ("continuous", True)})
        guarded, unguarded = (call.args[2] for call in run.call_args_list[2:])
        self.assertIn("pc = 3 /\\ Next", guarded)
        self.assertEqual(unguarded, guarded.replace("    /\\ d \\in pending\n", ""))
        for call in run.call_args_list:
            self.assertIn("KeepCursor = FALSE", call.args[3])
        # Replays that accept the gap, stop early or ignore the guard must fail.
        for counts in ((5, 4, 3, 5), (6, 3, 3, 5), (6, 4, 5, 5), (6, 4, 2, 5), (6, 4, 3, 3)):
            verify.side_effect = [{"distinct": n} for n in counts]
            with self.assertRaises(ValueError):
                dropped_samples("jar", model, config)
