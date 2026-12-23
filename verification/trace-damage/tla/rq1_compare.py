"""Compare two RQ1 runs (original vs mutant) at each observation level.

Usage: python3 rq1_compare.py ORIGINAL.json MUTANT.json OUTDIR
Writes OUTDIR/<name>_trace.json for tracecheck.py and prints one line per level.
"""
import json
import pathlib
import sys

def load(p):
    return json.loads(pathlib.Path(p).read_text())

def projected(run):
    w = run["snapshot"]
    return {"epoch": w["cursor"]["generation"], "paused": w.get("paused") is True,
            "idle": True, "retired": w.get("done") is True}

def strip(e, keep_claim):
    p = dict(e["payload"])
    if not keep_claim:
        p.pop("claim", None)
    return {"kind": e["kind"], "payload": p}

def commits(run):
    """Each committed watch event with the control generation current at its commit."""
    out, seen = [], 0
    events = run["effects"]["replay_events"]
    for obs in run["trace"]:
        if obs["action"] != "Finish":
            continue
        for e in events[seen:obs["events_so_far"]]:
            if e["kind"] == "jira_watch":
                c = e["payload"]["claim"]
                out.append({"claim": [c["generation"], c["sequence"]], "generation_at_commit": obs["epoch"],
                            "stale": c["generation"] != obs["epoch"]})
        seen = obs["events_so_far"]
    return out

LEVELS = [
    ("L0 final snapshot, model projection", projected),
    ("L0 final snapshot, raw jira_watch", lambda r: r["snapshot"]),
    ("L0 snapshot after reopening the DB", lambda r: r["snapshot_reopened"]),
    ("L1 ordered effects, no identity", lambda r: ([strip(e, False) for e in r["effects"]["replay_events"]], r["effects"]["health_events"])),
    ("L2 effects + claim identity", lambda r: [strip(e, True) for e in r["effects"]["replay_events"]]),
    ("L2 effects + claim + control generation", commits),
]

def diff_keys(a, b, prefix=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += diff_keys(a.get(k), b.get(k), f"{prefix}.{k}" if prefix else k)
        return out
    return [] if a == b else [f"{prefix}: {json.dumps(a)} vs {json.dumps(b)}"]

if __name__ == "__main__":
    a, b, out = load(sys.argv[1]), load(sys.argv[2]), pathlib.Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for name, run in (("rq1a_original", a), ("rq1a_mutant", b)):
        (out / f"{name}.json").write_text(json.dumps([{k: v for k, v in o.items()} for o in run["trace"]], indent=1))
    print(f"board calls {a['board_calls']} vs {b['board_calls']}; reports per pass {a['reports_per_pass']} vs {b['reports_per_pass']}")
    for label, f in LEVELS:
        x, y = f(a), f(b)
        same = x == y
        detail = "" if same else "; ".join(diff_keys(x, y)[:4]) if isinstance(x, dict) else f"{json.dumps(x)[:300]} || {json.dumps(y)[:300]}"
        print(f"{label}: {'SAME' if same else 'DIFFERENT'}{'  ' + detail if detail else ''}")
    print("commits original:", commits(a))
    print("commits mutant:  ", commits(b))
