## Can a burst delay a different thread despite a free slot?

The pinned [planner](https://github.com/chengcli/fridica/blob/676140a1868aca8a2d0def4f765a76ddbad9d6b9/src/threads/manager.rs#L26-L68)
selects ready threads at the start of a sweep. Each actor takes up to 64
turns. The manager joins the actors before selecting again. The
[service loops](https://github.com/chengcli/fridica/blob/676140a1868aca8a2d0def4f765a76ddbad9d6b9/src/threads/runtime.rs#L497-L541)
advance planning and delivery independently.

[The synthetic fixture](check_burst.py) gives two threads two slots. Thread A
has no wakes, four at tick 0, or the same four at ticks 0, 5, 10, 15. Thread B
receives one immediately eligible report at tick 1. Each decision costs two
ticks, commit to the queue costs one and delivery adds one. Polling resumes
one tick after a sweep. The refill control polls each free slot independently
at the same interval. Every row uses the same costs.

| Policy | B wait, idle | B wait, synchronized | B wait, staggered | Decision calls, synchronized / staggered |
| --- | ---: | ---: | ---: | ---: |
| Sweep | 0 | 12 | 3 | 5 / 5 |
| Refill | 0 | 0 | 0 | 5 / 5 |
| Sweep with grouping | 0 | 6 | 3 | 2 / 5 |
| Refill with grouping | 0 | 0 | 0 | 2 / 5 |

Wait runs from eligibility to selection. In the synchronized sweep, B is
selected at 13, decided at 15, queued at 16 and delivered at 17. Moving
B's receipt to tick 0 puts it in the initial snapshot and removes the wait.

The ordering depends on arrival time. Varying B's receipt over every integer
tick from 0 through 18 gives maximum waits of 12 and 3 for synchronized and
staggered sweeps. The corresponding sums over these 19 separate trials are
78 and 24 ticks. At tick 16 the ordering reverses. The synchronized batch has
already drained, while the staggered sweep delays B for three ticks. In this
sweep fixture, synchronization is neither necessary nor sufficient for the
delay: arrivals at ticks 0, 2, 10, 15 make B wait six ticks when its receipt is
at tick 1, and synchronized arrivals cause no wait when it is at tick 0 or 16.
Refill has zero wait in this grid because B always has a free slot and arrives
on a poll tick. Additional polling has no modeled cost.

The first two rows match total decision work for the loaded cases. The last two vary it deliberately.
One decision can account for all currently due items. Subsequent stale wakes
cost one observation tick each, following the
[quiet path](https://github.com/chengcli/fridica/blob/676140a1868aca8a2d0def4f765a76ddbad9d6b9/src/threads/actor.rs#L568-L579).
The fixture supplies two known obsolete signals to decline and keeps a live
mention and request deferred. [Tests](test_burst.py) require exactly one
disposition per duty. Costs of determining obsolescence and longer prompts
remain unmodeled.

This finite example isolates a delay caused by waiting for a sweep to finish.
A bound on service steps for an enrolled slot cannot guarantee elapsed time
to admission for a thread that became ready mid-sweep. This experiment
neither identifies the cause of any production delay nor demonstrates
starvation. Run `python3 check_burst.py` and `python3 -m unittest test_burst`
from this directory.
