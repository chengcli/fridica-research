"""Mapping and recorder controls on the RQ1 trace checks (CANOE-156 S2-4 / outline v2 section 5.4).

Usage: python3 controls.py OUTDIR
Reads the 18 full-trace specs already checked (gen3 late, gen4 pair B, gen5 race, gen6 pair C)
and writes one spec per damaged recording into OUTDIR. The model, the mapping (Step) and the
field comparisons are unchanged; only the recorded trace is damaged, the way a wrong mapping or
a faulty recorder would damage it:
  relabel/k/A    event k carries the step name A instead of its own (a mapping error)
  corrupt/k/f/v  field f of event k reads v instead of the recorded value; v ranges over the
                 field's whole type domain (TypeOK at the checked bounds), so the value is
                 well formed and only wrong
  swap/j/k       events j and k recorded in each other's place (j < k; Init stays first)
  drop/k         event k is missing and the rest follow without a gap (k < n: from the middle;
                 k = n: the last event)
  prefix/m       only the first m events were recorded (the tail is missing)
k counts events from 1 (1 = Init). TLC's verdict is read as in the RQ1 runs ('acc', 'rej@k').
The schedule check (summary script) asks a different question: would a driver that knows the
test's script of step names (as PR #213's replay.py does) see the damage before TLC runs?
"""
import itertools
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
BASES = {"gen3": "WatchWake", "gen4": "WatchWake", "gen5": "WatchWake", "gen6": "WatchClaims"}
ACTIONS = {
    "WatchWake": ["Start", "Toggle", "Finish", "FinishPartial", "Sweep", "Claim", "Settle", "Restart"],
    "WatchClaims": ["Start", "Toggle", "Finish"]}
DOMAIN = {  # TypeOK at the bounds the traces were checked with
    "WatchWake": {"epoch": range(0, 3), "paused": [False, True], "poll": range(0, 4),
                  "retired": [False, True], "due": ["none", "open", "handled"],
                  "token": ["none", "queued", "claimed", "spent"], "crash": range(0, 2)},
    "WatchClaims": {"gen": range(0, 3), "seq": range(0, 4), "paused": [False, True],
                    "retired": [False, True], "reports": range(0, 4),
                    "claim": [(g, s) for g in range(0, 3) for s in range(1, 4)]}}
TOKEN = re.compile(r'(\w+) \|-> (<<\s*-?\d+,\s*-?\d+\s*>>|"[^"]*"|TRUE|FALSE|-?\d+)')

def parse_value(s):
    if s in ("TRUE", "FALSE"):
        return s == "TRUE"
    if s.startswith('"'):
        return s[1:-1]
    if s.startswith("<<"):
        return tuple(int(x) for x in re.findall(r"-?\d+", s))
    return int(s)

def tla(v):
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, tuple):
        return "<<" + ", ".join(map(str, v)) + ">>"
    return str(v)

def split(text):
    m = re.search(r"^Trace == <<\n(.*?)\n>>\n", text, flags=re.S | re.M)
    recs = [dict((k, parse_value(v)) for k, v in TOKEN.findall(line)) for line in m.group(1).splitlines()]
    return text[:m.start(1)], recs, text[m.end(1):]

def render(head, recs, tail):
    lines = ["    [" + ", ".join(f"{k} |-> {tla(v)}" for k, v in r.items()) + "]" for r in recs]
    return head + ",\n".join(lines) + tail

def damaged(recs, model):
    n = len(recs)
    for k in range(2, n + 1):
        for a in ACTIONS[model]:
            if a != recs[k - 1]["action"]:
                r = [dict(x) for x in recs]; r[k - 1]["action"] = a
                yield "relabel", f"relabel/{k}/{a}", r
    for k in range(1, n + 1):
        for f, dom in DOMAIN[model].items():
            if f not in recs[k - 1]:
                continue
            if f == "claim" and recs[k - 1]["action"] != "Finish":
                continue  # the recorded claim is read only by Finish
            for v in dom:
                if v != recs[k - 1][f]:
                    r = [dict(x) for x in recs]; r[k - 1][f] = v
                    yield "corrupt", f"corrupt/{k}/{f}/{tla(v).replace(' ', '')}", r
    for j, k in itertools.combinations(range(2, n + 1), 2):
        r = [dict(x) for x in recs]; r[j - 1], r[k - 1] = r[k - 1], r[j - 1]
        yield "swap", f"swap/{j}/{k}", r
    for k in range(2, n + 1):
        yield "drop", f"drop/{k}", [dict(x) for i, x in enumerate(recs, 1) if i != k]
    for m in range(2, n):
        yield "prefix", f"prefix/{m}", [dict(x) for x in recs[:m]]

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    rows, scripts = [], {}
    for gen, model in BASES.items():
        for spec in sorted((HERE / gen).glob("*.tla")):
            if re.search(r"P\d+$", spec.stem):
                continue
            text, cfg = spec.read_text(), spec.with_suffix(".cfg").read_text()
            head, recs, tail = split(text)
            assert render(head, recs, tail) == text, spec  # the parser round-trips the checked spec
            scripts[spec.stem] = [r["action"] for r in recs]
            for i, (kind, tag, r) in enumerate(damaged(recs, model)):
                name = f"{spec.stem}K{i}"
                body = render(head, r, tail).replace(f"MODULE {spec.stem} ", f"MODULE {name} ", 1)
                (out / f"{name}.tla").write_text(body)
                (out / f"{name}.cfg").write_text(cfg)
                rows.append(f"{name} {model} {gen} {spec.stem} {kind} {tag} {','.join(x['action'] for x in r)}")
    (out / "INDEX").write_text("\n".join(rows) + "\n")
    (out / "SCRIPTS.json").write_text(json.dumps(scripts, indent=1))
    print(len(rows), "specs")
