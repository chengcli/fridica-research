"""Trace-constrained TLC check of an RQ1 pair C run against WatchClaims.

Usage: python3 tracecheck_c.py RUN.json OUTDIR NAME [--prefix K]
RUN.json is the cav_rq1_pair_c output. Each Start records the claim the poll
committed (the cursor right after its claim). Each Finish names its poll by
command; TLC must take Finish with that poll's claim and a complete page.
Observed fields (gen, seq, paused, retired, reports) must equal the recording.
NotDone is violated exactly when a legal path consumes the whole trace:
'violated' = accepted, 'no error' = rejected.
"""
import json
import pathlib
import sys

FIELDS = ("gen", "seq", "paused", "retired", "reports")

def tla(v):
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return f'"{v}"' if isinstance(v, str) else str(v)

def rows(run):
    claims, out = {}, []
    for o in run["trace"]:
        r = {f: o[f] for f in FIELDS}
        r["action"] = o["action"]
        if o["action"] == "Start":
            claims[o["command"]] = (o["gen"], o["seq"])
        if o["action"] == "Finish":
            r["claim"] = claims[o["command"]]
        else:
            r["claim"] = (0, 0)
        out.append(r)
    return out

def write(trace, out, name):
    recs = ",\n    ".join(
        "[" + ", ".join(f"{f} |-> {tla(s[f])}" for f in FIELDS)
        + f', claim |-> <<{s["claim"][0]}, {s["claim"][1]}>>, action |-> "{s["action"]}"]'
        for s in trace)
    def obs(k, p):
        return " /\\ ".join(f"{f}{p} = Trace[{k}].{f}" for f in FIELDS)
    mod = f"""---------------- MODULE {name} ----------------
EXTENDS WatchClaims, Sequences, Naturals
VARIABLE i
Trace == <<
    {recs}
>>
TraceInit == Init /\\ i = 1 /\\ {obs(1, "")}
Step == CASE Trace[i+1].action = "Start" -> Start
          [] Trace[i+1].action = "Toggle" -> Toggle
          [] Trace[i+1].action = "Finish" -> Finish(Trace[i+1].claim, TRUE)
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
    GenFence = TRUE
    SeqFence = TRUE
    CheckCoverage = TRUE
    MaxInflight = 2
INVARIANT NotDone
CHECK_DEADLOCK FALSE
"""
    (out / f"{name}.tla").write_text(mod)
    (out / f"{name}.cfg").write_text(cfg)

if __name__ == "__main__":
    run = json.loads(pathlib.Path(sys.argv[1]).read_text())
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    base = sys.argv[3]
    trace = rows(run)
    if trace[0]["action"] != "Init":
        raise SystemExit("trace must start with Init")
    k = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[4] == "--prefix" else len(trace)
    name = f"{base}P{k}" if k < len(trace) else base
    write(trace[:k], out, name)
    print(name, " -> ".join(f'{r["action"]}{"(" + str(r["claim"]) + ")" if r["action"] == "Finish" else ""}' for r in trace))
