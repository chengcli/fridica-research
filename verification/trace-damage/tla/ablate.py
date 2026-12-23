"""Observation ablation for the RQ1 trace checks (CANOE-156 S1-1 / outline v2 section 5).

Usage: python3 ablate.py OUTDIR [--pairs]
Reads the full-trace specs already checked in gen3 (pair A late), gen4 (pair B),
gen5 (race) and gen6 (pair C) and writes, for each, one spec per dropped
observation into OUTDIR:
  X<field>  the recorded value of <field> is no longer compared (TRUE in place of
            "<field> = Trace[1].<field>" and "<field>' = Trace[i+1].<field>");
            the model still computes <field>, TLC just may not check it.
  Xaction   the recorded step names are dropped: Step == Next (any model step).
  Xclaim    pair C only: Finish may use any claim in flight (the recorded claim is dropped).
  Xseqall   pair C only: seq dropped from the state and from the recorded claim
            (Finish keeps only the claim's generation).
  Xnone     the spec unchanged (checks that the base verdict reproduces).
With --bulk: Xallfields (every field dropped, step names kept) and Xeverything
(every field and the step names dropped: any model path of the trace's length).
With --pairs: every pair of the single drops above (fields, action, and claim for
pair C; tag "a+b"), to find what holds a verdict that no single drop changes.
The trace itself is unchanged. Dropping a comparison can only add accepted paths,
so a verdict can move only from rejected to accepted, or the first failing
observation can move later.
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
BASES = {  # gen dir -> model module
    "gen3": "WatchWake", "gen4": "WatchWake", "gen5": "WatchWake", "gen6": "WatchClaims"}

def fields_of(text):
    line = next(line for line in text.splitlines() if line.startswith("TraceInit =="))
    return re.findall(r"/\\ (\w+) = Trace\[1\]\.\1\b", line)

def drop_field(text, f):
    new, n = re.subn(rf"\b{f}'? = Trace\[(?:1|i\+1)\]\.{f}\b", "TRUE", text)
    assert n == 2, (f, n)
    return new

def drop_action(text):
    new, n = re.subn(r"Step == CASE .*?\n(?=TraceNext ==)", "Step == Next\n", text, flags=re.S)
    assert n == 1
    return new

def drop_claim(text, keep_gen=False):
    pick = (r"\\E c \\in inflight : c[1] = Trace[i+1].claim[1] /\\ Finish(c, TRUE)" if keep_gen
            else r"\\E c \\in inflight : Finish(c, TRUE)")
    new, n = re.subn(r"Finish\(Trace\[i\+1\]\.claim, TRUE\)", pick, text)
    assert n == 1
    return new

def variants(text, model):
    yield "none", text
    for f in fields_of(text):
        yield f, drop_field(text, f)
    yield "action", drop_action(text)
    if model == "WatchClaims":
        yield "claim", drop_claim(text)
        yield "seqall", drop_claim(drop_field(text, "seq"), keep_gen=True)

def apply(text, tag, model):
    if tag == "action":
        return drop_action(text)
    if tag == "claim":
        return drop_claim(text)
    return drop_field(text, tag)

def pair_variants(text, model):
    import itertools
    items = fields_of(text) + ["action"] + (["claim"] if model == "WatchClaims" else [])
    for a, b in itertools.combinations(items, 2):
        if {a, b} == {"action", "claim"}:
            continue  # Step == Next already drops the recorded claim: same as action alone
        yield f"{a}+{b}", apply(apply(text, a, model), b, model)

def bulk_variants(text, model):
    allf = text
    for f in fields_of(text):
        allf = drop_field(allf, f)
    yield "allfields", allf
    yield "everything", drop_action(allf)

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    pairs = "--pairs" in sys.argv[2:]
    bulk = "--bulk" in sys.argv[2:]
    rows = []
    for gen, model in BASES.items():
        for tla in sorted((HERE / gen).glob("*.tla")):
            if re.search(r"P\d+$", tla.stem):
                continue  # prefixes: the first failing observation comes from TLC's depth
            text, cfg = tla.read_text(), tla.with_suffix(".cfg").read_text()
            for tag, body in (pair_variants if pairs else bulk_variants if bulk else variants)(text, model):
                name = f"{tla.stem}X" + "X".join(tag.split("+"))
                body = body.replace(f"MODULE {tla.stem} ", f"MODULE {name} ", 1)
                (out / f"{name}.tla").write_text(body)
                (out / f"{name}.cfg").write_text(cfg)
                rows.append(f"{name} {model} {gen} {tla.stem} {tag}")
    (out / "INDEX").write_text("\n".join(rows) + "\n")
    print(len(rows), "specs")
