"""Check the FollowUp model and one named counterexample per removed guard."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
JAR_HASH = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
GUARDS = {
    "RequireEvidence": "NoSilentLoss",
    "CheckGeneration": "CurrentEvidence",
    "KeepHorizon": "ReviewOnFirstSweep",
}


def pinned_jar(path):
    jar = Path(path).resolve()
    if sha256(jar.read_bytes()).hexdigest() != JAR_HASH:
        raise ValueError("Expected the pinned TLA+ 1.7.4 JAR. See README.md.")
    return jar


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected exactly one {old!r}")
    return text.replace(old, new)


def run(jar, module, model, config):
    with tempfile.TemporaryDirectory() as directory:
        (Path(directory) / f"{module}.tla").write_text(model)
        (Path(directory) / f"{module}.cfg").write_text(config)
        return subprocess.run(
            ["java", "-XX:+UseParallelGC", "-Xmx512m", "-cp", str(jar), "tlc2.TLC", "-workers", "1", "-fp", "0", "-seed", "1", module],
            cwd=directory,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=90,
            text=True,
            check=False,
        )


ERRORS = {
    None: [],
    **{name: [f"Invariant {name} is violated.", "The behavior up to this point is:"] for name in GUARDS.values()},
    "SoftStutters": ["Action property SoftStutters is violated.", "The behavior up to this point is:"],
    "EventuallyAccounted": ["Temporal properties were violated.", "The following behavior constitutes a counter-example:"],
}


def verify(result, expected):
    out = result.stdout
    stats = re.findall(
        r"^(\d+) states generated, (\d+) distinct states found, "
        r"(\d+) states left on queue\.$",
        out,
        re.M,
    )
    # TLC 1.7.4 uses exit 13 for both action and temporal property violations.
    expected_code = 12 if expected in GUARDS.values() else 13 if expected else 0
    if result.returncode != expected_code or len(stats) != 1 or re.findall(r"^Error: (.*)$", out, re.M) != ERRORS[expected] or not re.search(r"^Finished in .* at \(.*\)\s*\Z", out, re.M):
        raise ValueError(f"unexpected TLC outcome for {expected or 'protected checks'}:\n{out}")
    generated, distinct, queued = map(int, stats[0])
    if not 0 < distinct <= generated or (queued and expected in (None, "EventuallyAccounted")):
        raise ValueError("incomplete exploration")
    report = dict(generated=generated, distinct=distinct, queued=queued, violation=expected)
    if expected is None:
        if "Model checking completed. No error has been found." not in out:
            raise ValueError("missing TLC success")
        return report
    states = re.findall(r"^State (\d+): <(\w+).*>\n((?:/\\ .*\n)+)", out, re.M)
    if len(states) < 2 or states[0][1] != "Initial" or [int(i) for i, _, _ in states] != list(range(1, out.count("State ") + 1)):
        raise ValueError("incomplete counterexample")
    actions = [action for _, action, _ in states]
    report["actions"] = actions[1:]
    if expected == "SoftStutters":
        generations = re.findall(r"^/\\ generation = (\d+)$", out, re.M)
        if actions != ["Initial", "Propose"] or generations != ["1", "2"]:
            raise ValueError("expected a proposal changing generation from 1 to 2")
    elif expected == "EventuallyAccounted":
        # An actual infinite suffix at the deadline, with neither outcome.
        back = re.findall(r"^Back to state (\d+): <(\w+)", out, re.M)
        if len(back) != 1 or not 1 <= int(back[0][0]) <= len(states) or actions[0] != "Initial" or "Tick" not in actions:
            raise ValueError("missing liveness cycle")
        start = int(back[0][0])
        for _, _, body in states[start - 1 :]:
            if any(f"/\\ {field}\n" not in body for field in ("now = 2", "retired = FALSE", "review = FALSE")):
                raise ValueError("expected an unresolved cycle at the deadline")
        report.update(back_to_state=start, closing_action=back[0][1])
    return report


def check(jar):
    jar = pinned_jar(jar)
    model = (HERE / "FollowUp.tla").read_text()
    config = (HERE / "FollowUp.cfg").read_text()
    report = {"protected": verify(run(jar, "FollowUp", model, config), None)}
    for guard, invariant in GUARDS.items():
        variant = replace_once(config, f"{guard} = TRUE", f"{guard} = FALSE")
        report[guard] = verify(run(jar, "FollowUp", model, variant), invariant)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path)
    print(json.dumps(check(parser.parse_args().jar), indent=2))
