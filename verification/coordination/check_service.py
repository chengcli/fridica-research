"""Check two-duty service policies and recovery controls using the pinned TLC release."""

import argparse
import json
from pathlib import Path
import re
import subprocess

from check import HERE, pinned_jar, replace_once, run, verify


def cases(config):
    if config.count("PROPERT") != 1 or not config.rstrip().endswith("INVARIANT TypeOK\nPROPERTY EachDutyServed\nCHECK_DEADLOCK FALSE"):
        raise ValueError("expected EachDutyServed as the only temporal property")
    arbitrary = replace_once(config, "RoundRobin = TRUE", "RoundRobin = FALSE")
    yield "global_only", arbitrary, True
    yield "per_duty", replace_once(arbitrary, "PerDuty = FALSE", "PerDuty = TRUE"), False
    yield "round_robin", config, False
    yield "reset_cursor", replace_once(config, "KeepCursor = TRUE", "KeepCursor = FALSE"), True


def starvation(out, reset):
    """Replay the prefix and closing edge. Every state must include pending B."""
    states = re.findall(
        r'^State (\d+): <(\w+).*>\n/\\ pending = \{("A", )?"B"\}\n'
        r'/\\ cursor = "([AB])"$',
        out,
        re.M,
    )
    (back,) = re.findall(r"^Back to state (\d+): <(\w+)", out, re.M)
    start = int(back[0]) - 1
    if not 0 <= start < len(states) or states[0][1:] != ("Initial", '"A", ', "A") or [int(s[0]) for s in states] != list(range(1, out.count("State ") + 1)):
        raise ValueError("expected a complete trace with B always pending")
    steps = []
    closing = (back[0], back[1], *states[start][2:])
    for before, (_, action, enrolled, cursor) in zip(states, states[1:] + [closing]):
        active, previous = bool(before[2]), before[3]
        if action == "Serve" and active and previous == "A":
            expected = (False, "B" if reset else "A")
            action = "Serve(A)"
        elif action == "ReenrollA" and not active:
            expected = (True, previous)
        elif action == "Restart" and reset and previous == "B":
            expected = (active, "A")
        else:
            raise ValueError("unexpected service transition")
        if (bool(enrolled), cursor) != expected:
            raise ValueError("wrong pending set or cursor")
        steps.append(action)
    cycle = steps[start:]
    if not {"Serve(A)", "ReenrollA"} <= set(cycle) or ("Restart" in cycle) != reset:
        raise ValueError("missing expected starvation cycle")
    return dict(prefix=steps[:start], cycle=cycle)


def temporal_result(result, name, fail):
    out = result.stdout
    if "Finished checking temporal properties" not in out:
        raise ValueError(f"{name}: incomplete temporal check\n{out}")
    if not fail:
        return verify(result, None)
    stats = re.findall(
        r"^(\d+) states generated, (\d+) distinct states found, "
        r"0 states left on queue\.$",
        out,
        re.M,
    )
    if result.returncode != 13 or len(stats) != 1 or re.findall(r"^Error: (.*)$", out, re.M) != ["Temporal properties were violated.", "The following behavior constitutes a counter-example:"] or not re.search(r"^Finished in .* at \(.*\)\s*\Z", out, re.M):
        raise ValueError(f"{name}: unexpected TLC result\n{out}")
    generated, distinct = map(int, stats[0])
    if not 0 < distinct <= generated:
        raise ValueError("invalid exploration counts")
    return dict(generated=generated, distinct=distinct, queued=0)


def outcome(result, name, fail):
    report = temporal_result(result, name, fail)
    if fail:
        report.update(violation="EachDutyServed", **starvation(result.stdout, name in ("reset_cursor", "reset_per_duty")))
    return report


def reset_fairness_cases(model, config):
    """Keep recovery and both guards fixed. Only B can be starved in this ring."""
    reset = replace_once(config, "KeepCursor = TRUE", "KeepCursor = FALSE")
    weak = replace_once(reset, "PerDuty = FALSE", "PerDuty = TRUE")
    strong_b = replace_once(model, "WF_vars(ServeB)", "SF_vars(ServeB)")
    yield "reset_per_duty", model, weak, True
    yield "reset_strong_b", strong_b, weak, False


def verify_parked(result):
    """A durable cursor at B can park while A is pending but disabled."""
    out = result.stdout
    stats = re.findall(
        r"^(\d+) states generated, (\d+) distinct states found, "
        r"(\d+) states left on queue\.$",
        out,
        re.M,
    )
    errors = re.findall(r"^Error: (.*)$", out, re.M)
    if result.returncode != 12 or len(stats) != 1 or errors != ["Invariant WorkConserving is violated.", "The behavior up to this point is:"] or not re.search(r"^Finished in .* at \(.*\)\s*\Z", out, re.M):
        raise ValueError("unexpected result for idle-slot control\n" + out)
    generated, distinct, queued = map(int, stats[0])
    states = re.findall(
        r"^State (\d+): <(\w+).*>\n/\\ pending = \{(.*)\}\n"
        r'/\\ cursor = "([AB])"$',
        out,
        re.M,
    )
    if not 0 < distinct <= generated or not states or states[0][1:] != ("Initial", '"A", "B"', "A") or states[-1][2:] != ('"A"', "B") or [int(s[0]) for s in states] != list(range(1, out.count("State ") + 1)):
        raise ValueError("expected a complete trace ending on an idle slot")
    return dict(generated=generated, distinct=distinct, queued=queued, violation="WorkConserving", actions=[s[1] for s in states[1:]], pending=["A"], cursor="B")


def eligibility(jar, model, config):
    # Fairness cannot force a disabled action. Test enablement separately.
    model = replace_once(model, "TypeOK ==", "WorkConserving == (pending # {}) => ENABLED Service\nTypeOK ==")
    safety = replace_once(config, "PROPERTY EachDutyServed", "INVARIANT WorkConserving")
    parked = replace_once(model, r" \/ cursor \notin pending", "")
    reset = replace_once(safety, "KeepCursor = TRUE", "KeepCursor = FALSE")
    # Allow any finite number of cursor-changing resets. A restart that
    # leaves the cursor unchanged is still permitted as stuttering.
    finite = replace_once(model, "Spec == Init", r"Spec == <>[][~Restart]_vars /\ Init")
    return {
        "skipping": verify(run(jar, "DutyService", model, safety), None),
        "parked": verify_parked(run(jar, "DutyService", parked, safety)),
        "reset_safety": verify(run(jar, "DutyService", model, reset), None),
        "finite_resets": outcome(run(jar, "DutyService", finite, reset + "\nPROPERTY EachDutyServed\n"), "finite_resets", False),
    }


def extension_fixture(module, model, config):
    """Explore safety alone. A decreasing path can end in fair stuttering."""
    if module == "FollowUp":
        spec = r"Spec == Init /\ [][Next]_vars /\ WF_vars(Tick) /\ WF_vars(Sweep)"
        prop = "EventuallyAccounted"
        fair = r"Tick \/ Sweep"
        rank = "(Horizon - now) + (IF swept THEN 0 ELSE 1)"
        bound = "Horizon + 1"
    elif module == "DutyService":
        spec = r"""Spec == Init /\ [][Next]_vars /\ WF_vars(Service)
             /\ (PerDuty => (WF_vars(ServeA) /\ WF_vars(ServeB)))"""
        prop = "EachDutyServed"
        fair = "Service"
        # Disabling the union also disables both individual actions.
        if r"Service == ServeA \/ ServeB" not in model.splitlines():
            raise ValueError("expected the union of both service actions")
        rank = r'(IF "A" \in pending THEN 1 ELSE 0) + (IF "B" \in pending THEN 1 ELSE 0)'
        bound = "2"
    else:
        raise ValueError("unknown fairness obligations")
    if "\n" + spec + "\n\n" not in model:
        raise ValueError("review fairness obligations before checking extensions")
    witness = rf"""Rank == {rank}
FairStep == {fair}
Drainable == /\ Rank \in 0..({bound})
             /\ (ENABLED <<FairStep>>_vars) => ENABLED (Next /\ (Rank' < Rank))"""
    cfg = replace_once(config, "SPECIFICATION Spec", "INIT Init\nNEXT Next")
    return replace_once(model, spec, witness), replace_once(cfg, "PROPERTY " + prop, "INVARIANT Drainable")


def fair_extensions(jar, model, config):
    follow = extension_fixture("FollowUp", (HERE / "FollowUp.tla").read_text(), (HERE / "FollowUp.cfg").read_text())
    results = {"follow_up": verify(run(jar, "FollowUp", *follow), None)}
    for name, variant, _ in cases(config):
        fixture = extension_fixture("DutyService", model, variant)
        results[name] = verify(run(jar, "DutyService", *fixture), None)

    # After A, B stays enabled in the fairness predicate but cannot run.
    broken = replace_once(model, "Next == Service", "Next == ServeA")
    result = run(jar, "DutyService", *extension_fixture("DutyService", broken, config))
    out = result.stdout
    if (
        result.returncode != 12
        or re.findall(r"^Error: (.*)$", out, re.M) != ["Invariant Drainable is violated.", "The behavior up to this point is:"]
        or re.findall(
            r"^State (\d+): <(\w+).*>\n/\\ pending = \{(.*)\}\n"
            r'/\\ cursor = "([AB])"$',
            out,
            re.M,
        )
        != [("1", "Initial", '"A", "B"', "A"), ("2", "Serve", '"B"', "B")]
        or not re.search(r"^Finished in .* at \(.*\)\s*\Z", out, re.M)
    ):
        raise ValueError("unexpected fair extension control\n" + out)
    results["missing_service_b"] = dict(violation="Drainable", actions=["Serve(A)"])
    return results


def poll_cases():
    for resets in ("none", "finite", "unrestricted"):
        for progress in ("weak", "finite_interruptions", "strong_commit"):
            flags = {
                "AllowReset": resets != "none",
                "FiniteReset": resets == "finite",
                "FiniteInterrupt": progress == "finite_interruptions",
                "StrongCommit": progress == "strong_commit",
            }
            cfg = "SPECIFICATION Spec\nPROPERTY Served\nCHECK_DEADLOCK FALSE\nCONSTANTS\n"
            cfg += "".join(f"{key} = {str(value).upper()}\n" for key, value in flags.items())
            yield resets, progress, cfg, resets == "unrestricted" or progress == "weak"


def poll_cycle(out, resets, progress):
    """Check the closing edge too. B must be pending in every state."""
    states = re.findall(
        r'^State (\d+): <(\w+).*?>\n/\\ pending = \{("A", )?"B"\}\n'
        r'/\\ phase = "(idle|busy|down)"\n/\\ cursor = "([AB])"$',
        out, re.M,
    )
    (back,) = re.findall(r"^Back to state (\d+): <(\w+)", out, re.M)
    start = int(back[0]) - 1
    if not 0 <= start < len(states) or states[0][1] != "Initial" or [int(s[0]) for s in states] != list(range(1, out.count("State ") + 1)):
        raise ValueError("incomplete poll trace or B served")
    observed = [(phase, bool(a), cursor) for _, _, a, phase, cursor in states]
    actions = [s[1] for s in states[1:]] + [back[1]]
    cycle = actions[start:]
    # Replay the prefix and closing edge with B always pending. Committing
    # when A is absent or the cursor points at B would have served B.
    state = ("idle", True, "A")
    visited = [state]
    for action in actions:
        phase, pending_a, cursor = state
        if action == "Start" and phase == "idle":
            state = ("busy", pending_a, cursor)
        elif action == "Interrupt" and phase == "busy":
            state = ("down", pending_a, cursor)
        elif action == "Recover" and phase == "down":
            state = ("idle", pending_a, cursor)
        elif action == "Reset" and resets != "none" and phase == "idle" and cursor == "B":
            state = ("idle", pending_a, "A")
        elif action == "Enroll" and phase == "idle" and not pending_a:
            state = ("idle", True, cursor)
        elif action == "Commit" and state == ("busy", True, "A"):
            state = ("idle", False, "B")
        else:
            raise ValueError("unexpected poll action")
        visited.append(state)
    if observed != visited[:-1]:
        raise ValueError("poll states disagree with replay")
    if state != visited[start] or "Start" not in cycle:
        raise ValueError("poll cycle did not close or made no attempt")
    if "Reset" in cycle and resets != "unrestricted":
        raise ValueError("infinitely many resets")
    if progress == "finite_interruptions" and "Interrupt" in cycle:
        raise ValueError("infinitely many interruptions")
    if progress == "strong_commit" and "Commit" not in cycle:
        raise ValueError("unfair commit")
    return dict(prefix=actions[:start], cycle=cycle)


def completion_case(cfg, progress):
    # Ask a separate question on exactly the same executions.
    return replace_once(cfg, "PROPERTY Served", "PROPERTY Completions"), progress == "weak"


def check_polls(jar):
    model = (HERE / "Poll.tla").read_text()
    reports, commits = {}, {}
    for resets, progress, cfg, fail in poll_cases():
        name = f"{resets}_resets_{progress}"
        result = run(jar, "Poll", model, cfg)
        report = temporal_result(result, name, fail)
        if fail:
            report.update(violation="Served", **poll_cycle(result.stdout, resets, progress))
        reports[name] = report

        commit_cfg, fail = completion_case(cfg, progress)
        result = run(jar, "Poll", model, commit_cfg)
        commit = temporal_result(result, name + "_commits", fail)
        if fail:
            # Require the common witness with B still pending. A cycle
            # repeatedly serving A would refute Served but not Completions.
            witness = poll_cycle(result.stdout, resets, progress)
            if "Commit" in witness["cycle"]:
                raise ValueError("expected a poll cycle without any commit")
            commit.update(violation="Completions", **witness)
        commits[name] = commit
    return reports, commits


def check(jar, fridica_root=None):
    jar = pinned_jar(jar)
    model = (HERE / "DutyService.tla").read_text()
    config = (HERE / "DutyService.cfg").read_text()
    report = {name: outcome(run(jar, "DutyService", model, variant), name, fail) for name, variant, fail in cases(config)}
    report["reset_fairness"] = {name: outcome(run(jar, "DutyService", source, cfg), name, fail) for name, source, cfg, fail in reset_fairness_cases(model, config)}
    report["eligibility"] = eligibility(jar, model, config)
    report["fair_extensions"] = fair_extensions(jar, model, config)
    report["polls"], report["poll_commits"] = check_polls(jar)
    report["dropped_samples"] = dropped_samples(jar, model, config)
    if fridica_root is not None:
        report["rust_replay"] = check_rust(jar, fridica_root)
        report["window_comparison"] = compare_windows(jar, model, config, report["rust_replay"])
    return report


SCHEDULE = ("Init", "Service", "Restart", "ReenrollA", "Service")


def observation(state):
    """Whitelist the entire projection before writing any TLA+ literals."""
    if not isinstance(state, dict) or state.keys() != {"pending", "cursor"} or state["pending"] not in ([], ["A"], ["B"], ["A", "B"]) or state["cursor"] not in ("A", "B"):
        raise ValueError("unknown duty snapshot")
    members = ", ".join(map(json.dumps, state["pending"]))
    return "<<{" + members + "}, " + json.dumps(state["cursor"]) + ">>"


def replay_module(model, config, states, schedule=SCHEDULE):
    if not schedule or schedule[0] != "Init" or not set(schedule[1:]) <= {"Service", "Restart", "ReenrollA", "Next"}:
        raise ValueError("unknown service action")
    if not isinstance(states, list) or len(states) != len(schedule):
        raise ValueError("incomplete or extra service observations")
    observations = ", ".join(map(observation, states))
    steps = "\n".join(f"        \\/ (pc = {index} /\\ {action})" for index, action in enumerate(schedule[1:], start=1))
    (end,) = re.findall(r"^={4,}$", model, re.M)
    # Every snapshot fixes both variables. There is at most one state per
    # program counter, even when a restart is a stutter in the base model.
    replay = rf"""VARIABLE pc
Observed == <<{observations}>>
ReplayInit == Init /\ pc = 1 /\ vars = Observed[1]
ReplayNext ==
    /\ pc < {len(schedule)}
    /\ Next
    /\
{steps}
    /\ pc' = pc + 1
    /\ vars' = Observed[pc']
"""
    cfg = replace_once(config, "SPECIFICATION Spec", "INIT ReplayInit\nNEXT ReplayNext")
    cfg = replace_once(cfg, "PROPERTY EachDutyServed\n", "")
    return replace_once(model, end, replay + end), cfg


def b_selected(state):
    """Direct test for the two-slot ring. Score only windows with B pending."""
    observation(state)
    pending = state["pending"]
    if "B" not in pending:
        raise ValueError("B must remain pending throughout the window")
    first = state["cursor"] if state["cursor"] in pending else pending[0]
    return first == "B"


def window_verdict(samples):
    """None marks a missing snapshot, including history lost by the observer.

    "drop" means B was seen ineligible at least once in the window. It does
    not mean that B was eligible earlier and then lost eligibility.
    """
    if not samples:
        raise ValueError("empty observation window")
    labels = [None if s is None else b_selected(s) for s in samples]
    if False in labels:
        return "drop"
    return "unknown" if None in labels else "continuous"


def check_window(jar, model, config, states, schedule, start, expected):
    """Compare both tests to fixed labels. Require the entire legal replay."""
    source, cfg = replay_module(model, config, states, schedule)
    window = states[start:start + len(expected)]
    direct = "".join("T" if b_selected(s) else "F" for s in window)
    if start < 0 or not expected or direct != expected:
        raise ValueError(f"direct labels {direct} differ from {expected}")
    labels = ", ".join("TRUE" if v == "T" else "FALSE" for v in expected)
    invariant = rf"""BLabels == IF pc > {start} /\ pc <= {start + len(expected)}
           THEN (ENABLED ServeB) = <<{labels}>>[pc - {start}]
           ELSE TRUE
"""
    source = replace_once(source, "ReplayInit ==", invariant + "ReplayInit ==")
    result = verify(run(jar, "DutyService", source, cfg + "\nINVARIANT BLabels\n"), None)
    if result["distinct"] != len(states):
        raise ValueError("incomplete eligibility replay")
    return {"labels": direct, "verdict": window_verdict(window), "matched": result["distinct"]}


def compare_windows(jar, model, config, captures):
    """Finite windows only. Keep the durable-policy mismatch in rust_replay."""
    durable = captures["durable"]["states"]
    reset = captures["reset"]["states"]
    reset_cfg = replace_once(config, "KeepCursor = TRUE", "KeepCursor = FALSE")
    # After the first service through re-enrollment, before the next selection.
    report = {
        "durable": check_window(jar, model, config, durable, SCHEDULE, 1, "TTT"),
        "reset": check_window(jar, model, reset_cfg, reset, SCHEDULE, 1, "TTF"),
    }
    # Two legal completions in the SAME reset model. Only the prefix through
    # the first Restart is shared. Everything after it here is a model fixture.
    x = reset[2]
    steady = reset[:3] + [x, x, x]
    drop = reset + [x]
    if drop != list(TRANSIENT):
        raise ValueError("dropped-sample control must use the same transient path")
    restarts = SCHEDULE[:3] + ("Restart",) * 3
    report["steady"] = check_window(jar, model, reset_cfg, steady, restarts, 2, "TTTT")
    report["transient"] = check_window(jar, model, reset_cfg, drop, SCHEDULE + ("Restart",), 2, "TFTT")

    # Only visible projections and their positions are available. A pair of
    # checked completions with opposite verdicts witnesses ambiguity.
    for name, indices in (("endpoints", (0, 3)), ("history_lost", (3,))):
        views = [[state if i in indices else None for i, state in enumerate(trace[2:])]
                 for trace in (steady, drop)]
        compatible = sorted({report[case]["verdict"] for case in ("steady", "transient")})
        if views[0] != views[1] or compatible != ["continuous", "drop"]:
            raise ValueError("expected indistinguishable views with different full verdicts")
        direct = window_verdict(views[0])
        naive = window_verdict([sample for sample in views[0] if sample is not None])
        if direct != "unknown" or naive != "continuous":
            raise ValueError("unexpected coverage control")
        report[name] = {"direct": direct, "compatible": compatible, "ignoring_gaps": naive}
    # With a known complete prefix, one bit is sufficient. Keep its value
    # through the final restart instead of replaying the prefix afterwards.
    for name, trace in (("steady", steady), ("transient", drop)):
        saw_drop = any(not b_selected(state) for state in trace[2:-1])
        resumed = "drop" if saw_drop or not b_selected(trace[-1]) else "continuous"
        if resumed != report[name]["verdict"]:
            raise ValueError("retained summary disagrees with complete history")
        report[name]["retained_bit"] = resumed

    # A pending-only observer also misses the drop on the complete Rust trace.
    report["pending_only"] = "continuous" if all("B" in s["pending"] for s in reset[1:4]) else "drop"
    return report


X = {"pending": ["B"], "cursor": "A"}
Y = {"pending": ["B"], "cursor": "B"}
F = {"pending": ["A", "B"], "cursor": "A"}
# The synthetic transient path of compare_windows. Its scored window is X, F, Y, X.
TRANSIENT = (F, Y, X, F, Y, X)


def successors(state, keep_cursor):
    """The DutyService transition rules for round robin, written without TLC."""
    observation(state)
    pending, cursor = state["pending"], state["cursor"]
    steps = [("Restart", {"pending": pending, "cursor": cursor if keep_cursor else "A"})]
    if pending:
        duty = cursor if cursor in pending else pending[0]
        steps.append(("Service", {"pending": [d for d in pending if d != duty], "cursor": "B" if duty == "A" else "A"}))
    if "A" not in pending:
        steps.append(("ReenrollA", {"pending": ["A"] + pending, "cursor": cursor}))
    return steps


def direct_replay(states, keep_cursor):
    """Match the longest prefix with one action per step. List every action explaining each step."""
    if not states or states[0] != F:
        raise ValueError("expected a history from the initial state")
    actions = []
    for before, after in zip(states, states[1:]):
        legal = [action for action, state in successors(before, keep_cursor) if state == after]
        if not legal:
            break
        actions.append(legal)
    return {"matched": len(actions) + 1, "actions": actions}


def dropped_samples(jar, model, config):
    """Lose samples from the transient window without marking the gap."""
    reset_cfg = replace_once(config, "KeepCursor = TRUE", "KeepCursor = FALSE")
    full, one, both = (list(TRANSIENT[:3] + tail) for tail in (TRANSIENT[3:], (Y, X), (X,)))
    report = {
        "complete": check_window(jar, model, reset_cfg, full, SCHEDULE + ("Restart",), 2, "TFTT"),
        "both_missing": check_window(jar, model, reset_cfg, both, SCHEDULE[:3] + ("Restart",), 2, "TT"),
    }
    # The replay takes exactly one action of Next between received samples. A
    # short match rules out every choice of one action per step. The gap is
    # still legal as two actions, ReenrollA then Serve(A). Without the pending
    # guard, serving an absent A explains the gap in one action. That control
    # must accept the same history.
    unguarded = replace_once(model, "    /\\ d \\in pending\n", "")
    matched = {}
    for name, source in (("guarded", model), ("unguarded", unguarded)):
        matched[name] = verify(run(jar, "DutyService", *replay_module(source, reset_cfg, one, ("Init",) + ("Next",) * 4)), None)["distinct"]
    # The replay reaches X and cannot go from X to Y in one action.
    if matched != {"guarded": 3, "unguarded": 5}:
        raise ValueError(f"unexpected replay with one sample missing: {matched}")
    report["one_missing"] = {"verdict": window_verdict(one[2:]), "matched": matched["guarded"], "without_pending_guard": matched["unguarded"]}
    if [report[name]["verdict"] for name in ("complete", "one_missing", "both_missing")] != ["drop", "continuous", "continuous"]:
        raise ValueError("unexpected direct verdict with unmarked gaps")
    # Does the same detection need a model checker? Compare the direct rules.
    for name, states in (("complete", full), ("one_missing", one), ("both_missing", both)):
        direct = direct_replay(states, keep_cursor=False)
        if direct["matched"] != report[name]["matched"]:
            raise ValueError(f"{name}: direct transitions disagree with TLC")
        report[name].update(samples=len(states), legal=direct["matched"] == len(states), direct_transitions=direct)
    return report


def check_rust(jar, fridica_root):
    root = Path(fridica_root).resolve()
    if not all((root / name).is_file() for name in ("Cargo.toml", "Cargo.lock", "tests/duty_service.rs")):
        raise ValueError(f"{root} must be a Fridica checkout with the locked duty_service fixture")
    capture = subprocess.run(
        ["cargo", "test", "--locked", "--test", "duty_service", "--", "--nocapture"],
        cwd=root,
        timeout=1200,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if capture.returncode:
        raise RuntimeError("duty capture failed\n" + capture.stdout[-2000:])
    model = (HERE / "DutyService.tla").read_text()
    config = (HERE / "DutyService.cfg").read_text()
    report = {}
    for line in capture.stdout.splitlines():
        _, marker, data = line.partition("DUTY_TRACE ")
        if not marker:
            continue
        trace = json.loads(data)
        if not isinstance(trace, dict) or trace.keys() != {"case", "states"}:
            raise ValueError("invalid duty trace")
        case = trace["case"]
        if case not in ("durable", "reset") or case in report:
            raise ValueError("unexpected duty trace")
        instrumented, cfg = replay_module(model, config, trace["states"])
        checked = verify(run(jar, "DutyService", instrumented, cfg), None)
        length = checked["distinct"]
        expected = len(SCHEDULE) if case == "durable" else SCHEDULE.index("Restart")
        if length != expected:
            raise ValueError(f"{case}: matched {length} observations, expected {expected}")
        report[case] = dict(matched_prefix=length, states=trace["states"], mismatch=None if length == len(SCHEDULE) else SCHEDULE[length])
    if report.keys() != {"durable", "reset"}:
        raise ValueError("missing Rust duty capture")
    # A malformed capture dropping pending work would also diverge at Restart.
    # Require the two runs to differ at recovery by the injected cursor reset only.
    durable = report["durable"]["states"]
    reset = report["reset"]["states"]
    recovery = SCHEDULE.index("Restart")
    if reset[:recovery] != durable[:recovery] or reset[recovery] != dict(durable[recovery], cursor="A"):
        raise ValueError("expected only a cursor reset at recovery")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path)
    parser.add_argument("--fridica-root", type=Path, help="also run and replay the SQLite duty test in this trusted Fridica checkout")
    args = parser.parse_args()
    print(json.dumps(check(args.jar, args.fridica_root), indent=2))
