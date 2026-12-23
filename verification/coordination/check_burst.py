"""Synthetic two-thread schedules. Units are integer ticks, independent of wall time."""

import json

# Only the two explicitly flagged signals are known to be obsolete.
DUTIES = ("obsolete-1", "obsolete-2", "mention", "request")
ARRIVALS = {"idle": (), "synchronized": (0, 0, 0, 0), "staggered": (0, 5, 10, 15)}
DECIDE, COMMIT, SEND, POLL, OBSERVE = 2, 1, 1, 1, 1
BATCH_LIMIT = 64


def simulate(arrivals, *, refill=False, group=False, receipt=1):
    """Run A's wakes and B's report with two slots and at most one actor per thread.

    Arrivals at a tick are visible before selection. No quota or eligibility delays.
    A thread can keep taking turns until idle or capped. B has just one result.
    """
    if len(arrivals) not in (0, len(DUTIES)) or list(arrivals) != sorted(arrivals):
        raise ValueError("expected the ordered four-duty load or the idle control")
    if any(type(t) is not int or t < 0 for t in (*arrivals, receipt)):
        raise ValueError("arrival times must be nonnegative integer ticks")
    ready = dict(zip(DUTIES, arrivals))
    ledger = {}
    turns = []
    wake = 0
    selected = None
    tick = 0
    next_a_poll = 0
    while wake < len(arrivals) or selected is None:
        # A sweep admits only actors ready at this instant. Independent slots
        # instead poll each tick, even while the other thread is busy.
        if selected is None and receipt <= tick:
            selected = tick
        if tick < next_a_poll:
            tick += POLL
            continue
        end = tick
        for _ in range(BATCH_LIMIT):
            if wake == len(arrivals) or arrivals[wake] > end:
                break
            duty = DUTIES[wake]
            wake += 1
            if duty in ledger:
                # A previous decision already accounted for this wake.
                end += OBSERVE
                continue
            batch = [d for d in ready if ready[d] <= end and d not in ledger] if group else [duty]
            turns.append(batch)
            end += DECIDE + COMMIT
            for item in batch:
                ledger[item] = "declined" if item.startswith("obsolete-") else "deferred"
        next_a_poll = end + POLL
        if refill:
            tick += POLL
        else:
            # Both actors must finish before another ready-set snapshot.
            b_end = selected + DECIDE + COMMIT if selected == tick else tick
            tick = max(end, b_end) + POLL

    decision = selected + DECIDE
    queued = decision + COMMIT
    return {
        "report": {
            "received": receipt, "eligible": receipt, "selected": selected,
            "decided": decision, "queued": queued, "delivered": queued + SEND,
        },
        "selection_wait": selected - receipt,
        "decision_calls": len(turns) + 1,  # includes B
        "wake_batches": turns,
        "dispositions": ledger,
    }


def check():
    report = {}
    for policy, refill, group in [
        ("sweep", False, False),
        ("refill", True, False),
        ("sweep_grouped", False, True),
        ("refill_grouped", True, True),
    ]:
        report[policy] = {name: simulate(times, refill=refill, group=group) for name, times in ARRIVALS.items()}
    return report


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
