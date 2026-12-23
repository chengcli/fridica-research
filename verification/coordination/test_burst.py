"""Fixed schedules and negative controls for the synthetic two-thread comparison."""

import unittest
from unittest import mock

from check_burst import ARRIVALS, DUTIES, check, simulate


class BurstTest(unittest.TestCase):
    def test_selection_delay_is_separate_from_processing_and_delivery(self):
        results = check()
        for policy, expected in [
            ("sweep", (0, 12, 3)),
            ("refill", (0, 0, 0)),
            ("sweep_grouped", (0, 6, 3)),
            ("refill_grouped", (0, 0, 0)),
        ]:
            by_load = results[policy]
            self.assertEqual(tuple(row["selection_wait"] for row in by_load.values()), expected)
            for row in by_load.values():
                b = row["report"]
                self.assertEqual((b["received"], b["eligible"]), (1, 1))
                self.assertEqual(b["decided"] - b["selected"], 2)
                self.assertEqual(b["queued"] - b["decided"], 1)
                self.assertEqual(b["delivered"] - b["queued"], 1)

    def test_matched_work_and_exact_accounting(self):
        for policy, by_load in check().items():
            self.assertEqual(by_load["idle"]["decision_calls"], 1)
            self.assertEqual(by_load["idle"]["dispositions"], {})
            for name in ("synchronized", "staggered"):
                row = by_load[name]
                grouped = name == "synchronized" and policy.endswith("_grouped")
                self.assertEqual(row["decision_calls"], 2 if grouped else 5)
                self.assertCountEqual([d for batch in row["wake_batches"] for d in batch], DUTIES)
                self.assertEqual(row["dispositions"], {
                    "obsolete-1": "declined", "obsolete-2": "declined",
                    "mention": "deferred", "request": "deferred",
                })

    def test_a_report_in_the_initial_snapshot_uses_the_second_slot(self):
        for grouped in (False, True):
            row = simulate(ARRIVALS["synchronized"], group=grouped, receipt=0)
            self.assertEqual(row["selection_wait"], 0)
            self.assertEqual(row["report"]["delivered"], 4)

    def test_actor_can_take_new_work_during_a_sweep(self):
        # A sees the second duty at its next turn even though the ready
        # snapshot at tick zero contained just the first one.
        row = simulate((0, 2, 10, 15), group=True)
        self.assertEqual(row["report"]["selected"], 7)
        self.assertEqual(row["wake_batches"][:2], [["obsolete-1"], ["obsolete-2"]])

    def test_actor_yields_after_64_turns(self):
        # Four wakes cannot reach the cap. Give A 65, all at tick zero. Each
        # turn costs three ticks, so the first sweep ends at 64 * 3 + 1 = 193.
        # The last wake must wait for the next sweep, which also admits B.
        duties = tuple(f"duty-{i}" for i in range(65))
        with mock.patch("check_burst.DUTIES", duties):
            row = simulate((0,) * 65)
        self.assertEqual(row["report"]["selected"], 193)
        self.assertEqual(row["wake_batches"], [[d] for d in duties])

    def test_sweep_waits_for_the_report_actor(self):
        # B runs alone from tick 0 to 3. A's wakes arrive meanwhile, so the
        # sweep must hold them until tick 4 and one grouped decision covers all.
        row = simulate((1, 2, 3, 4), group=True, receipt=0)
        self.assertEqual(row["wake_batches"], [list(DUTIES)])
        self.assertEqual(row["decision_calls"], 2)
        # Independent slots let A start at tick 1, before the others arrive.
        row = simulate((1, 2, 3, 4), group=True, receipt=0, refill=True)
        self.assertEqual(row["wake_batches"], [list(DUTIES[:1]), list(DUTIES[1:])])

    def test_wait_depends_on_report_arrival(self):
        # Cover tick zero through completion of the final staggered decision.
        for load, total, maximum in (("idle", 0, 0), ("synchronized", 78, 12), ("staggered", 24, 3)):
            waits = [simulate(ARRIVALS[load], receipt=t)["selection_wait"] for t in range(19)]
            self.assertEqual((sum(waits), max(waits)), (total, maximum))
            self.assertTrue(all(simulate(ARRIVALS[load], receipt=t, refill=True)["selection_wait"] == 0
                                for t in range(19)))
        self.assertEqual(simulate(ARRIVALS["synchronized"], receipt=16)["selection_wait"], 0)
        self.assertEqual(simulate(ARRIVALS["staggered"], receipt=16)["selection_wait"], 3)
