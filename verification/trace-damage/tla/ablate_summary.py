"""Summarise the observation ablation (ablate.py + TLC outputs).

Usage: python3 ablate_summary.py ABLDIR [--json OUT]
       python3 ablate_summary.py PAIRDIR --singles rq1/ablation.json [--json OUT]
Verdict per spec: 'acc' = a legal path consumes the whole trace (NotDone violated),
'rej@k' = no legal path; k = first observation no path reaches (TLC depth + 1),
'ERR' = TLC did not finish (parse error etc.).
"""
import json
import pathlib
import re
import sys

LABEL = {  # base spec -> row label
    "Rq1AOriginal": "late (pair A) orig", "Rq1AMutant": "late (pair A) skip_claim",
    "Rq1BOrig": "pair B orig", "Rq1BM1": "pair B m1", "Rq1BM2": "pair B m2", "Rq1BM12": "pair B m12",
    "Rq1ROrig": "race orig", "Rq1RM1": "race m1", "Rq1RM2": "race m2", "Rq1RM12": "race m12",
    "Rq1CSameOrig": "pair C same orig", "Rq1CSameNoSequence": "pair C same no_sequence",
    "Rq1CSameNoGeneration": "pair C same no_generation", "Rq1CSameSkipClaim": "pair C same skip_claim",
    "Rq1COlderOrig": "pair C older orig", "Rq1COlderNoSequence": "pair C older no_sequence",
    "Rq1COlderNoGeneration": "pair C older no_generation", "Rq1COlderSkipClaim": "pair C older skip_claim"}
ORDER = list(LABEL)

def verdict(out):
    t = out.read_text() if out.exists() else ""
    if "Invariant NotDone is violated" in t:
        return "acc"
    if "No error has been found" in t:
        if re.search(r"Finished computing initial states: 0 distinct states", t):
            return "rej@1"  # no initial state matches the first record (TLC still prints depth 1)
        d = re.search(r"depth of the complete state graph search is (\d+)", t)
        return f"rej@{int(d.group(1)) + 1}" if d else "rej@?"
    return "ERR"

if __name__ == "__main__":
    d = pathlib.Path(sys.argv[1])
    res = {}
    for line in (d / "INDEX").read_text().split("\n"):
        if not line:
            continue
        name, model, gen, base, tag = line.split()
        res.setdefault(base, {"_model": model, "_dir": gen})[tag] = verdict(d / f"{name}.out")
    if any("+" in t for r in res.values() for t in r):
        # pairs: list, per run, the pairs that change its verdict (from rq1/ablation.json singles)
        singles = json.loads(pathlib.Path(sys.argv[sys.argv.index("--singles") + 1]).read_text())
        for base in ORDER:
            r, s = res.get(base), singles.get(base)
            if not r:
                continue
            base_v = s["none"]
            flips = [t for t, v in r.items() if not t.startswith("_") and v != base_v]
            new = [t for t in flips if all(s.get(x) == base_v for x in t.split("+"))]
            print(f"{LABEL[base]} ({base_v}): {len(r) - 2} pairs, {len(flips)} change it; "
                  f"of those, neither drop alone does: {', '.join(f'{t} -> {r[t]}' for t in new) or 'none'}")
        errs = [(b, t) for b, r in res.items() for t, v in r.items() if v == "ERR" and not t.startswith("_")]
        print("\nERR:", errs or "none")
        if "--json" in sys.argv:
            pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(res, indent=1))
        sys.exit(0)
    singles = (json.loads(pathlib.Path(sys.argv[sys.argv.index("--singles") + 1]).read_text())
               if "--singles" in sys.argv else {})
    tags_by_model = {}
    for base, r in res.items():  # union of the dropped observations, in first-seen order
        tags = tags_by_model.setdefault(r["_model"], [])
        tags += [t for t in r if not t.startswith("_") and t not in tags]
    for model, tags in tags_by_model.items():
        print(f"\n{model}: columns = dropped observation ('none' = full check; bold = differs from it)")
        print("| run | " + " | ".join(tags) + " |")
        print("|---|" + "---|" * len(tags))
        for base in ORDER:
            r = res.get(base)
            if r and r["_model"] == model:
                cells = []
                for t in tags:
                    v = r.get(t, "n/a")  # n/a: the trace does not record this field
                    base_v = r["none"] if "none" in r else singles[base]["none"]
                    cells.append(f"**{v}**" if v not in ("n/a", base_v) else v)
                print(f"| {LABEL[base]} | " + " | ".join(cells) + " |")
    errs = [(b, t) for b, r in res.items() for t, v in r.items() if v == "ERR" and not t.startswith("_")]
    print("\nERR:", errs or "none")
    if "--json" in sys.argv:
        pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(res, indent=1))
