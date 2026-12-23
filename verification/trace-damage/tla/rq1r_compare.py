"""Compare the race runs (pause between claim and thread load): original vs each mutant.
Usage: python3 rq1r_compare.py RQ1_DIR GEN_DIR
"""
import json
import pathlib
import re
import sys
d, gen = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
V = ("orig", "m1", "m2", "m12")
runs = {v: json.loads((d / f"race_{v}.json").read_text()) for v in V}
def raced_snapshot(r):
    return next(o["raw"] for o in r["trace"] if o["event"] == "ActorStepRacedByPause")
def final(r):
    e = r["effects"]
    return {"inbox": e["thread_inbox"], "obligations": e["obligations"], "parent_turns": e["parent_turns"], "parent_calls": r["parent_calls"]}
def reopened(r):
    e = r["after_reopen"]
    return {"inbox": e["thread_inbox"], "obligations": e["obligations"], "parent_turns": e["parent_turns"]}
def effects(r):
    return [(e["kind"], e["payload"]) for e in r["effects"]["replay_events"]]
def events_plain(r):
    return [(e["tbl"], e["kind"], e["old"], e["new"]) for e in r["events"] if e["tbl"] != "test"]
def events_control(r):
    return [(e["tbl"], e["kind"], e["old"], e["new"], e["control"]) for e in r["events"] if e["tbl"] != "test"]
def tlc(v):
    name = f"Rq1R{v.title()}"
    full = (gen / f"{name}.out").read_text()
    if "Invariant NotDone is violated" in full:
        return "accepted"
    ks = sorted(int(m.group(1)) for p in gen.glob(f"{name}P*.out")
                if (m := re.search(r"P(\d+)\.out$", p.name)) and "No error has been found" in p.read_text())
    return f"rejected at observation {ks[0]}" if ks else "rejected"
levels = [("final snapshot", final), ("snapshot after reopen", reopened), ("snapshot right after the raced step", raced_snapshot),
          ("committed effects (replay_events)", effects), ("state changes in commit order, no control", events_plain),
          ("state changes + control at commit", events_control)]
print("variant: race fired | steps | parent calls")
for v, r in runs.items():
    print(f"  {v} ({r['variant']}): {r['race_fired']} | {r['steps']} | {r['parent_calls']}")
for label, f in levels:
    print(label + ": " + ", ".join(f"{v} {'same' if f(runs[v]) == f(runs['orig']) else 'DIFFERENT'}" for v in V[1:]))
print("TLC: " + ", ".join(f"{v} {tlc(v)}" for v in V))
for v in V[1:]:
    a, b = events_control(runs["orig"]), events_control(runs[v])
    if a != b:
        print(f"{v} events: orig {a}\n   vs {b}")
for v in V:
    print(f"{v} raced snapshot {raced_snapshot(runs[v])} final {final(runs[v])}")
