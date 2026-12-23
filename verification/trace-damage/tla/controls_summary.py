"""Summarise the mapping/recorder controls (controls.py + TLC outputs).

Usage: python3 controls_summary.py CTLDIR rq1/ablation.json [--json OUT] [--list]
For each base run (full-check verdict from the ablation's 'none' column) and each kind of damage:
  - on runs the full check ACCEPTS (originals and the mutants it cannot see): how many damaged
    recordings TLC rejects (the damage is detected) and where the first failing observation lies
    relative to the damaged event; the rest stay accepted (the damage is invisible to the model);
  - on runs it REJECTS (mutants): how many damaged recordings TLC now accepts (the damage hides
    the bug) and how many are rejected at another step.
Layered driver (PR #213 style): a recording whose step names differ from the schedule's script
(relabel, drop, prefix, swaps of different steps) is 'inconclusive' before TLC runs; the rest go to
TLC ('acc' / 'rej'); a TLC failure is also 'inconclusive'.
"""
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ablate_summary import LABEL, ORDER, verdict  # same verdict reading as the RQ1 runs

KINDS = ["relabel", "corrupt", "swap", "drop", "prefix"]

def pos(tag):
    """The first damaged event (1-based) of a tag; None for prefix."""
    p = tag.split("/")
    return None if p[0] == "prefix" else int(p[1])

def at(v):
    return int(v.split("@")[1]) if v.startswith("rej@") and v[4:].isdigit() else None

if __name__ == "__main__":
    d = pathlib.Path(sys.argv[1])
    base_v = {b: r["none"] for b, r in json.loads(pathlib.Path(sys.argv[2]).read_text()).items()}
    scripts = json.loads((d / "SCRIPTS.json").read_text())
    res = collections.defaultdict(list)
    for line in (d / "INDEX").read_text().split("\n"):
        if line:
            name, model, gen, base, kind, tag, acts = line.split()
            v = verdict(d / f"{name}.out")
            res[base].append(dict(name=name, kind=kind, tag=tag, v=v,
                                  script_ok=acts.split(",") == scripts[base]))
    out = {"per_run": {}, "layered": {}, "undetected": {}, "masking": {}}
    print("TLC on the damaged recording, per run and kind of damage.")
    print("Accepted runs: 'detected/total (at the damaged event, later)'. Rejected runs: 'now accepted / total; rejected elsewhere'.\n")
    print("| run (full check) | " + " | ".join(KINDS) + " |")
    print("|---|" + "---|" * len(KINDS))
    for base in ORDER:
        rows, bv = res.get(base, []), base_v[base]
        cells, rec = [], {}
        for k in KINDS:
            rs = [r for r in rows if r["kind"] == k]
            if bv == "acc":
                det = [r for r in rs if r["v"].startswith("rej")]
                same = sum(1 for r in det if pos(r["tag"]) is not None and at(r["v"]) == pos(r["tag"]))
                later = sum(1 for r in det if pos(r["tag"]) is not None and at(r["v"]) and at(r["v"]) > pos(r["tag"]))
                early = sum(1 for r in det if pos(r["tag"]) is not None and at(r["v"]) and at(r["v"]) < pos(r["tag"]))
                cells.append(f"{len(det)}/{len(rs)}" + (f" ({same}, {later})" if k != "prefix" else "")
                             + (f" EARLY {early}" if early else ""))
                rec[k] = dict(total=len(rs), detected=len(det), at_damage=same, later=later, earlier=early)
                out["undetected"].setdefault(base, {})[k] = [r["tag"] for r in rs if r["v"] == "acc"]
            else:
                acc = [r for r in rs if r["v"] == "acc"]
                moved = [r for r in rs if r["v"].startswith("rej") and r["v"] != bv]
                cells.append(f"{len(acc)}/{len(rs)}; {len(moved)}")
                rec[k] = dict(total=len(rs), now_accepted=len(acc), rejected_elsewhere=len(moved))
                out["masking"].setdefault(base, {})[k] = [r["tag"] for r in acc]
            err = [r["tag"] for r in rs if r["v"] == "ERR"]
            if err:
                cells[-1] += f" ERR {len(err)}"
                rec[k]["err"] = err
        out["per_run"][base] = dict(full_check=bv, **rec)
        print(f"| {LABEL[base]} ({bv}) | " + " | ".join(cells) + " |")
    print("\nLayered driver: script check first (step names and count as scheduled), then TLC.")
    print("| kind | specs | inconclusive (script) | TLC rejects | TLC accepts | TLC failed |")
    print("|---|---|---|---|---|---|")
    for k in KINDS:
        for side in ("acc", "rej"):
            rs = [r for b in ORDER for r in res[b] if r["kind"] == k and (base_v[b] == "acc") == (side == "acc")]
            inc = sum(1 for r in rs if not r["script_ok"])
            tl = [r for r in rs if r["script_ok"]]
            c = collections.Counter("rej" if r["v"].startswith("rej") else r["v"] for r in tl)
            out["layered"][f"{k}/{side}"] = dict(specs=len(rs), inconclusive=inc, rej=c["rej"], acc=c["acc"], err=c["ERR"])
            print(f"| {k} on {'accepted' if side == 'acc' else 'rejected'} runs | {len(rs)} | {inc} | {c['rej']} | {c['acc']} | {c['ERR']} |")
    errs = [(b, r["tag"]) for b in res for r in res[b] if r["v"] == "ERR"]
    print("\nERR:", errs or "none")
    if "--list" in sys.argv:
        print("\nDamage TLC cannot see on accepted runs:")
        for b, ks in out["undetected"].items():
            for k, tags in ks.items():
                if tags:
                    print(f"  {LABEL[b]} {k}: {' '.join(tags)}")
        print("\nDamage that hides a rejected mutant:")
        for b, ks in out["masking"].items():
            for k, tags in ks.items():
                if tags:
                    print(f"  {LABEL[b]} {k}: {' '.join(tags)}")
    if "--json" in sys.argv:
        pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1))
