"""Compare RQ1 pair C runs (two claims in one generation) and the late schedule.
Usage: python3 rq1c_compare.py RQ1_DIR GEN_DIR
"""
import json
import pathlib
import re
import sys
d, gen = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
V = ("orig", "no_sequence", "no_generation", "skip_claim")

def load(p):
    return json.loads(p.read_text())

def model_proj(r):
    o = r["trace"][-1]
    return {k: o[k] for k in ("gen", "seq", "paused", "retired")}
def raw(r):
    return r["snapshot"]
def asks(r):
    return r["obligations"]
def effects_plain(r):
    out = []
    for e in r["effects"]["replay_events"]:
        p = dict(e["payload"]) if isinstance(e["payload"], dict) else e["payload"]
        if isinstance(p, dict):
            p.pop("claim", None)
        out.append((e["kind"], json.dumps(p, sort_keys=True)))
    return out
def effects_claim(r):
    return [(e["kind"], json.dumps(e["payload"], sort_keys=True)) for e in r["effects"]["replay_events"]]

def cname(pages, v):
    return "Rq1C" + pages.title() + "".join(w.title() for w in v.split("_"))

def tlc(name):
    full = (gen / f"{name}.out").read_text()
    if "Invariant NotDone is violated" in full:
        return "accepted"
    ks = sorted(int(m.group(1)) for p in gen.glob(f"{name}P*.out")
                if (m := re.search(r"P(\d+)\.out$", p.name)) and "No error has been found" in p.read_text())
    return f"rejected at observation {ks[0]}" if ks else "rejected"

levels = [("projected final state (gen, seq, paused, retired)", model_proj),
          ("raw jira_watch snapshot", raw), ("obligations (asks)", asks),
          ("committed effects without claim", effects_plain), ("committed effects with claim", effects_claim)]
for pages in ("same", "older"):
    runs = {v: load(d / f"pair_c_{pages}_{v}.json") for v in V}
    print(f"== pair C, pages {pages}")
    for v, r in runs.items():
        print(f"  {v}: reports A/B {r['reports_a']}/{r['reports_b']}, committed claims {r['committed_claims']}, open asks {r['trace'][-1]['open_asks']}, stalled {r['trace'][-1]['stalled']}")
    for label, f in levels:
        print("  " + label + ": " + ", ".join(f"{v} {'same' if f(runs[v]) == f(runs['orig']) else 'DIFFERENT'}" for v in V[1:]))
    print("  TLC: " + ", ".join(f"{v} {tlc(cname(pages, v))}" for v in V))
    for v in V[1:]:
        if asks(runs[v]) != asks(runs["orig"]):
            print(f"  {v} obligations: {asks(runs[v])}")
print("== late schedule (pair A test) under the new mutants")
late = {v: load(d / f"pair_a_late_{v}.json") for v in ("orig", "no_sequence", "no_generation")}
for v in ("no_sequence", "no_generation"):
    same = late[v]["snapshot"] == late["orig"]["snapshot"] and late[v]["effects"] == late["orig"]["effects"]
    print(f"  {v}: snapshot and effects {'same as original' if same else 'DIFFERENT'}; reports per pass {late[v]['reports_per_pass']} (orig {late['orig']['reports_per_pass']})")
