"""Check advisory steps in FollowUp and Dispatch. Isolate sweep fairness in FollowUp."""

import argparse
import json
from pathlib import Path
import re

from check import HERE, pinned_jar, replace_once, run, verify


def generate_monitor(model, soft_actions, advisory_variables):
    """Instrument a flat module with one VARIABLES line, vars tuple and Next disjunction."""

    def names(items):
        items = (items,) if isinstance(items, str) else tuple(items)
        if not items or any(not isinstance(s, str) or not re.fullmatch(r"[A-Za-z]\w*", s, re.ASCII) for s in items) or len(set(items)) != len(items):
            raise ValueError("expected distinct TLA+ identifiers")
        return items

    (declaration,) = re.findall(r"^VARIABLES (.*)$", model, re.M)
    variables = names(declaration.split(", "))
    (actions,) = re.findall(r"^Next == (.*)$", model, re.M)
    branches = names(actions.split(r" \/ "))
    soft = names(soft_actions)
    advisory = names(advisory_variables)
    if f"vars == <<{declaration}>>" not in model.splitlines() or not set(advisory) < set(variables) or not set(soft) <= set(branches) or re.search(r"^(Hard|SoftStutters) ==", model, re.M):
        raise ValueError("invalid state or action partition")
    hard = ", ".join(v for v in variables if v not in advisory)
    condition = soft[0] if len(soft) == 1 else "(" + r" \/ ".join(sorted(soft)) + ")"
    monitor = f"Hard == <<{hard}>>\nSoftStutters == [][{condition} => UNCHANGED Hard]_vars\n"
    (end,) = re.findall(r"^={4,}$", model, re.M)
    return replace_once(model, end, monitor + end)


def cases(model, config):
    # TLC reports liveness failures without naming the temporal property.
    # Require the intended original checks before attributing a counterexample.
    checks = "INVARIANTS TypeOK NoSilentLoss CurrentEvidence ReviewOnFirstSweep\nPROPERTY EventuallyAccounted\nCHECK_DEADLOCK FALSE"
    if not config.rstrip().endswith(checks) or config.count("PROPERT") != 1 or r"EventuallyAccounted == <>[](retired \/ review)" not in model.splitlines() or r"Spec == Init /\ [][Next]_vars /\ WF_vars(Tick) /\ WF_vars(Sweep)" not in model.splitlines():
        raise ValueError("unexpected FollowUp checks")
    monitored = generate_monitor(model, ["Propose"], ["checkpoint"])
    checked = config + "\nPROPERTY SoftStutters\n"
    # Add a generation write to Propose only. All original choices remain.
    (hard,) = re.findall(r"^Hard == (.*)$", monitored, re.M)
    frame = f"UNCHANGED {hard}"
    altered = r"generation' \in {generation, 2} /\ " + replace_once(frame, "generation, ", "")
    mutant = replace_once(monitored, frame, altered)
    unfair = replace_once(monitored, r" /\ WF_vars(Sweep)", "")
    safety = replace_once(checked, "PROPERTY EventuallyAccounted\n", "")
    yield "protected", monitored, checked, None
    yield "generation_original_checks", mutant, config, None
    yield "generation_monitored", mutant, checked, "SoftStutters"
    yield "unfair_safety", unfair, safety, None
    yield "unfair_liveness", unfair, checked, "EventuallyAccounted"


def check(jar, fridica_root=None):
    jar = pinned_jar(jar)
    variants = cases((HERE / "FollowUp.tla").read_text(), (HERE / "FollowUp.cfg").read_text())
    report = {name: verify(run(jar, "FollowUp", model, config), expected) for name, model, config, expected in variants}
    if fridica_root is not None:
        directory = Path(fridica_root).resolve() / "verification" / "coordination"
        model = generate_monitor((directory / "Dispatch.tla").read_text(), ["Read"], ["readAt"])
        config = (directory / "Dispatch.cfg").read_text() + "\nPROPERTY SoftStutters\n"
        report["dispatch_protected"] = verify(run(jar, "Dispatch", model, config), None)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path)
    parser.add_argument("--fridica-root", type=Path, help="also check Dispatch from this trusted Fridica checkout")
    args = parser.parse_args()
    print(json.dumps(check(args.jar, args.fridica_root), indent=2))
