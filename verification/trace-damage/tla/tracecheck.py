"""Trace-constrained TLC check of a recorded Fridica trace against WatchWake.

Usage: python3 tracecheck.py TRACE.json OUTDIR [--prefix K]
Writes OUTDIR/<Name>.tla and .cfg: TLC may only take the action named by each
recorded step, and every observed field (epoch, paused, poll, retired) must equal
the recording. The invariant NotDone is violated exactly when a legal path
consumes the whole trace, so 'violated' = trace accepted, 'no error' = rejected.
"""
import json
import pathlib
import sys

ACTIONS = {"Start": "Start", "Toggle": "Toggle", "Finish": "Finish(TRUE)",
           "FinishPartial": "Finish(FALSE)", "Sweep": "Sweep", "Claim": "Claim",
           "Settle": "Settle", "Restart": "Restart"}
FIELDS = ("epoch", "paused", "poll", "retired")
WAKE_FIELDS = FIELDS + ("due", "token", "crash")

def tla(v):
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return f'"{v}"' if isinstance(v, str) else str(v)

def write(trace, out, name):
    FIELDS = WAKE_FIELDS if all("token" in s for s in trace) else globals()["FIELDS"]
    recs = ",\n    ".join(
        "[" + ", ".join(f"{f} |-> {tla(s[f])}" for f in FIELDS) + f', action |-> "{s["action"]}"]'
        for s in trace)
    def obs(k, p):
        return " /\\ ".join(f"{f}{p} = Trace[{k}].{f}" for f in FIELDS)
    act = "\n          [] ".join(f'Trace[i+1].action = "{a}" -> {m}' for a, m in ACTIONS.items())
    mod = f"""---------------- MODULE {name} ----------------
EXTENDS WatchWake, Sequences, Naturals
VARIABLE i
Trace == <<
    {recs}
>>
TraceInit == Init /\\ i = 1 /\\ {obs(1, "")}
Step == CASE {act}
TraceNext == /\\ i < Len(Trace)
             /\\ Step
             /\\ {obs("i+1", "'")}
             /\\ i' = i + 1
TraceSpec == TraceInit /\\ [][TraceNext]_<<vars, i>>
NotDone == i < Len(Trace)
=============================================
"""
    cfg = """SPECIFICATION TraceSpec
CONSTANTS
    Fence = TRUE
    CheckCoverage = TRUE
    KeepWake = TRUE
INVARIANT NotDone
CHECK_DEADLOCK FALSE
"""
    (out / f"{name}.tla").write_text(mod)
    (out / f"{name}.cfg").write_text(cfg)

if __name__ == "__main__":
    trace = json.loads(pathlib.Path(sys.argv[1]).read_text())
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    if trace[0]["action"] != "Init":
        raise SystemExit("trace must start with Init")
    stem = pathlib.Path(sys.argv[1]).stem.title().replace("_", "")
    k = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == "--prefix" else len(trace)
    name = f"{stem}P{k}" if k < len(trace) else stem
    write(trace[:k], out, name)
    print(name)
