"""End-to-end tests with Fridica-shaped snapshots and no external effects."""
import asyncio
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from fridica_research import cli
from fridica_research.supervisor import engine
from fridica_research.supervisor.journal import journal
from fridica_research.supervisor.project import RESOURCES, load

TEMPLATE = (RESOURCES / "project.toml").read_text()
SPEC = (TEMPLATE.replace("example-study", "recovery")
        .replace("2027-", "2099-").replace("0" * 24, "b" * 24)
        .replace("UOWNER", "U1").replace('"UWRITER"', '"U2", "U3"').replace('"UCRITIC"', '"U4", "U5"')
        .replace("example.atlassian.net", "test.atlassian.net"))


@pytest.fixture
def project(tmp_path):
    f = tmp_path / "study.toml"
    f.write_text(SPEC)
    return load(f)


@pytest.mark.parametrize("bad", [
    'owner = ["U1", "U6"]', 'writers = []', 'adversaries = []', 'writers = ["U4"]',
    'adversaries = ["U1"]', 'writers = ["U3","U3"]', 'owner = ""', 'kind = "workshop"',
    'deadline = 2026-04-01', 'deadline = 2026-04-01T00:00:00', 'description = ""', 'topic = " "',
    'venue = ""', 'board = true', 'sprint = 0', 'project = "a:b"', 'discussion = "#paper"',
    'tracker = "#latest"', 'hours = [25]', 'timezone = "No/Such"', 'overleaf = "https://other.site"',
    'backend = "bash"', 'jira_site = "https://elsewhere.net"', 'machine = "local && false"',
])
def test_reject_invalid_contract(project, bad):
    key = bad.split()[0]
    text = "\n".join(bad if row.startswith(key + " = ") else row for row in SPEC.splitlines())
    assert text != SPEC.rstrip()
    project.path.write_text(text)
    with pytest.raises(ValueError):
        load(project.path)


def test_owner_missing_and_extra_keys(project):
    for text in (SPEC.replace('owner = "U1"', ""), SPEC + '\nextra = "x"'):
        project.path.write_text(text)
        with pytest.raises(ValueError):
            load(project.path)


class Daemon:
    def __init__(self, project):
        self.project = project
        self.calls = []
        self.views = {}
        self.fail = False
        for thread in (project.discussion, project.jira["tracker"]):
            ts = thread.split(":")[1]
            key = {"workspace": "T1", "channel": "C1", "channel_name": "research", "root_ts": ts}
            self.views[thread] = {
                "session": {"control": "active", "driver": "parent", "key": key, "id": "T1:C1:" + ts},
                "messages": [{"text": "root", "ts": ts, "thread_ts": "", "sender": "U1", "generated": False}],
                "memory": {"charter": {"author_is_owner": True, "author": "U1", "root_ts": ts}}, "outbox": [],
            }
        self.view = self.views[project.discussion]
        self.rows = [dict(key="DEMO-1", summary="Initial sprint", status="To Do", done=False)]
        self.n = 0

    def status(self):
        return dict(owner="U1", observe_only=False, slack="connected", slack_catchup_gaps={})

    def thread(self, target):
        return deepcopy(self.views[target])

    def jira(self, target, project, board, sprint):
        return dict(board_verified=True, project=project, board=board, sprint_id=sprint, issues=deepcopy(self.rows))

    def instruct(self, target, text, client_id):
        self.calls.append((target, text, client_id))
        if self.fail:
            raise RuntimeError("lost intake response")
        return {"instruction_id": len(self.calls), "client_id": client_id}

    def say(self, text, sender="U1", generated=False):
        self.n += 1
        ts = f"1700000001.{self.n:06}"
        thread_ts = self.view["session"]["key"]["root_ts"]
        self.view["messages"].append(dict(text=text, ts=ts, sender=sender, generated=generated, thread_ts=thread_ts))
        return ts

    def echo(self, ref, *, wrong=False):
        _, text, _ = next(call for call in self.calls if call[2] == ref)
        body = ("changed scope " + ref) if wrong else text.split("\n\n")[-1]
        ts = self.say(body, generated=True)
        self.view["outbox"].append(dict(state="sent", text=body, sent_ts=ts, session_id=self.view["session"]["id"],
                                       channel="C1", thread_ts=self.view["session"]["key"]["root_ts"]))

    def run(self):
        return engine.wake(self.project, api=self, dispatch=True)

    def ready(self, operation=""):
        if operation:
            engine.capture(self.project, "improvement", "Fix starvation?", "trace", "before/after", operation)
        item = self.run()["items"][0]
        key = item["id"]
        self.echo(item["proposal"])
        self.say("research agree " + key)
        assert self.run()["items"][0]["phase"] == "agreed"
        assert self.calls[-1][0] == self.project.jira["tracker"]
        self.rows.append(dict(key="DEMO-2", summary=f"[{key}] Work", status="In Progress", done=False))
        assert self.run()["items"][0]["phase"] == "active"
        return key


def test_preview_read_only_and_duplicate_wakes(project):
    api = Daemon(project)
    one = engine.wake(project, api=api)
    assert one["plan"] and not api.calls and not project.state_dir.exists()
    state = api.run()
    assert state["last_wake"]["initial_visible_window"]
    assert state["items"][0]["phase"] == "proposed"
    previous = list(api.calls)
    again = api.run()
    assert again["last_wake"]["observed_messages"] == 0
    assert api.calls == previous
    assert len(previous) == 2
    assert (project.state_dir / "state.sqlite3").stat().st_mode & 0o777 == 0o600


def test_named_signals_and_private_carryover(project):
    api = Daemon(project)
    api.say("research? Is the bound tight?", "U2", True)
    api.say("research? Is the bound tight?", "U3")
    api.rows[0]["summary"] = "[improvement] Compare restart delays"
    first = engine.capture(project, "research", "What if?", "private/a", "direct control")
    second = engine.capture(project, "research", "What if?", "private/b", "direct control")
    assert first["id"] == second["id"] and len(second["sources"]) == 2
    state = api.run()
    assert state["last_wake"]["incoming"] == [first["id"]]
    assert not any("private/" in call[1] for call in api.calls)
    assert len(state["items"]) == 4
    candidate = state["items"][-1]
    assert candidate["candidates"] == ["DEMO-1"]
    api.echo(candidate["proposal"])
    api.say("research agree " + candidate["id"])
    state = api.run()
    assert state["items"][-1]["issue"] == "DEMO-1"
    assert len(state["last_wake"]["incoming"]) == 4
    assert not any(a["kind"] == "track" for a in state["actions"])


def test_approval_requires_correct_owner_receipt_and_order(project, monkeypatch):
    # Invalid inputs must not short-circuit the discussion window.
    monkeypatch.setattr(engine, "time", lambda: 1700000002)
    api = Daemon(project)
    item = api.run()["items"][0]
    key = item["id"]
    api.say("research agree " + key)
    api.echo(item["proposal"])
    api.say("research agree " + key, "U4")
    api.say("research agree " + key, generated=True)
    api.say("research agree " + key + " maybe")
    assert api.run()["items"][0]["phase"] == "discussed"
    with pytest.raises(ValueError, match="verified Slack"):
        engine.command(project, key, "assign", {})
    api.say("research decline " + key + " already known")
    assert api.run()["items"][0]["phase"] == "declined"
    api.say("research agree " + key)
    assert api.run()["items"][0]["phase"] == "declined"


@pytest.mark.parametrize("elapsed", [1799, 1800])
@pytest.mark.parametrize("reply", ["manual", "automated", "peer", "early", "absent"])
def test_delayed_receipt_reconciles_earlier_owner_input(project, monkeypatch, elapsed, reply):
    api = Daemon(project)
    item = api.run()["items"][0]
    command = "research agree " + item["id"]
    if reply == "early":
        api.say(command)
    api.echo(item["proposal"])
    delayed = api.view["outbox"].pop()
    if reply in ("manual", "automated", "peer"):
        api.say(command, sender="U2" if reply == "peer" else "U1", generated=reply == "automated")
    cursor = api.view["messages"][-1]["ts"]
    monkeypatch.setattr(engine, "time", lambda: float(delayed["sent_ts"]) + elapsed)
    before = api.run()
    assert before["cursor"] == cursor
    assert before["items"][0]["phase"] == "proposed"
    assert not any(a["kind"] == "track" for a in before["actions"])
    api.view["outbox"].append(delayed)

    # At expiry the phase alone cannot distinguish a manual decision from silence.
    basis = "owner" if reply == "manual" else "undisputed" if elapsed == 1800 else None
    for _ in range(2):
        state = api.run()
        result = state["items"][0]
        assert result["phase"] == ("agreed" if basis else "discussed")
        assert result.get("decision_basis") == basis
        assert result.get("decision_ts") == (cursor if reply == "manual" else None)
        assert sum(a["kind"] == "track" for a in state["actions"]) == int(bool(basis))
    assert sum(target == project.jira["tracker"] for target, _, _ in api.calls) == int(bool(basis))


def test_delayed_receipt_needs_proposal_echo_even_with_reply_and_cursor(project, monkeypatch):
    api = Daemon(project)
    item = api.run()["items"][0]
    api.echo(item["proposal"])
    delayed = api.view["outbox"].pop()
    reply = api.say("research agree " + item["id"])
    monkeypatch.setattr(engine, "time", lambda: float(delayed["sent_ts"]) + 1799)
    assert api.run()["cursor"] == reply
    history = api.view["messages"]
    api.view["messages"] = history[-1:]
    api.view["outbox"].append(delayed)
    assert api.run()["items"][0]["phase"] == "proposed"
    assert not any(target == project.jira["tracker"] for target, _, _ in api.calls)
    api.view["messages"] = history[-2:]
    result = api.run()["items"][0]
    assert result["decision_basis"] == "owner"
    assert result["decision_ts"] == reply
    assert sum(a["kind"] == "track" for a in api.run()["actions"]) == 1


def test_altered_proposal_is_not_approval(project):
    api = Daemon(project)
    item = api.run()["items"][0]
    api.echo(item["proposal"], wrong=True)
    api.say("research agree " + item["id"])
    assert "mismatch" in api.run()["items"][0]["blocker"]


def test_retry_reuses_identical_intent(project):
    api = Daemon(project)
    api.fail = True
    with pytest.raises(RuntimeError):
        api.run()
    api.fail = False
    api.run()
    assert api.calls[0] == api.calls[1]
    assert not any(a["state"] == "prepared" for a in engine.status(project)["actions"])


def test_visible_gap_and_concurrent_writer(project):
    api = Daemon(project)
    api.run()
    api.view["messages"].clear()
    ts = api.say("manual recovery")
    with pytest.raises(ValueError, match="gap"):
        api.run()
    with journal(project, True):
        with pytest.raises(RuntimeError, match="running"):
            api.run()
    assert engine.checkpoint(project, ts, "Reconciled archive", api)["to"] == ts
    assert api.run()["round"] == 2


def test_roster_review_lease_and_jira_closure(project):
    api = Daemon(project)
    key = api.ready()

    def call(action, **kw):
        return engine.command(project, key, action, kw, dispatch=True, api=api)

    for role, user in (("adversary", "U5"), ("owner", "U1"), ("agent", "replay"), ("writer", "U3")):
        assert call("assign", role=role, recipient=user, task="Read r3")["state"] == "queued"
    with pytest.raises(ValueError, match="outside"):
        call("assign", role="adversary", recipient="U2", task="Read")
    with pytest.raises(ValueError, match="profile"):
        call("assign", role="agent", recipient="other", task="Read")
    with pytest.raises(ValueError, match="Another writer"):
        call("assign", role="writer", recipient="U2", task="Edit")
    for verb in ("respond", "refute", "evidence"):
        call("review", recipient="U4", decision=verb, reason="Supply data", revision="r3")
    call("review", recipient="U3", decision="revise", reason="Tighten", revision="r3")
    review = call("review", recipient="U3", decision="accept", reason="Checked", revision="r4")
    with pytest.raises(ValueError, match="review"):
        call("finish", outcome="complete")
    api.echo(review["client_id"])
    assert api.run()["editor"] is None
    with pytest.raises(ValueError, match="evidence"):
        call("finish", outcome="complete")
    engine.evidence(project, key, "Verified passage", "r4 §3", "pass")
    call("finish", outcome="complete")
    assert api.run()["items"][0]["phase"] == "finishing"
    api.rows[-1]["done"] = True
    assert api.run()["items"][0]["phase"] == "closed"


def test_revocation_and_ambiguous_jira(project):
    api = Daemon(project)
    key = api.ready()
    api.rows.append(dict(key="DEMO-3", summary=f"[{key}] Duplicate", status="To Do", done=False))
    assert "Ambiguous" in api.run()["items"][0]["blocker"]
    with pytest.raises(ValueError, match="ambiguous"):
        engine.command(project, key, "assign", dict(role="owner", recipient="U1", task="Test"), dispatch=True, api=api)
    api.say("research decline " + key + " stop")
    assert api.run()["items"][0]["phase"] == "declined"


def test_scope_and_deadline(project):
    Daemon(project).run()
    old = datetime(2001, 1, 1, tzinfo=timezone.utc)
    expired = replace(project, study={**project.study, "deadline": old})
    assert engine.status(expired)["items"]
    with pytest.raises(ValueError, match="deadline"):
        engine.wake(expired, dispatch=True)
    with pytest.raises(ValueError, match="identity"):
        engine.status(replace(project, team={**project.team, "owner": "U7"}))


def test_lifecycle_preflight_and_crash_boundary(project, monkeypatch):
    api = Daemon(project)
    key = api.ready("restart")
    with pytest.raises(ValueError, match="evidence"):
        engine.lifecycle(project, key, apply=True, api=api)
    engine.evidence(project, key, "Control failed", "run 42", "fail")
    with pytest.raises(ValueError, match="passing"):
        engine.lifecycle(project, key, apply=True, api=api)
    engine.evidence(project, key, "Regression passed", "run 43", "pass")

    def fake(action, settings, *, apply, before_change):
        if fake.busy:
            raise RuntimeError("busy")
        before_change()
        raise RuntimeError("lost connection")

    fake.busy = True
    monkeypatch.setattr(engine.operations, "lifecycle", fake)
    with pytest.raises(RuntimeError, match="busy"):
        engine.lifecycle(project, key, apply=True, api=api)
    fake.busy = False
    with pytest.raises(RuntimeError, match="lost"):
        engine.lifecycle(project, key, apply=True, api=api)
    with pytest.raises(ValueError, match="unused"):
        engine.lifecycle(project, key, apply=True, api=api)


def test_staged_config_bound_to_consent(project):
    staged = project.path.parent / "candidate"
    staged.write_text("version 1")
    project.runtime["staged_config"] = str(staged)
    api = Daemon(project)
    key = api.ready("reconfigure")
    staged.write_text("version 2")
    with pytest.raises(ValueError, match="changed"):
        engine.lifecycle(project, key, apply=True, api=api)


def test_role_skill_install_cli(project, tmp_path):
    args = ["sprint", "-p", str(project.path)]
    assert cli.main(args + ["validate"]) == 0
    path = tmp_path / "client" / "skills"
    install = args + ["install", "--client", "codex", "--directory", str(path)]
    assert cli.main(install) == 0
    skill = path / "fridica-research" / "SKILL.md"
    skill.write_text("user edits")
    assert cli.main(install) == 1
    assert skill.read_text() == "user edits"
    assert cli.main(install + ["--backup"]) == 0
    assert (path.parent / "skills-backups/fridica-research.bak/SKILL.md").read_text() == "user edits"
    assert len(list(path.glob("*/SKILL.md"))) == 4
    assert cli.main(args + ["capture", "research", "Question", "--source", "Q", "--test", "X"]) == 0
    assert cli.main(args + ["status"]) == 0


def test_mcp_tools(project):
    from fridica_research.supervisor.server import build_server

    async def run():
        readonly = build_server(project)
        assert all(t.outputSchema for t in await readonly.list_tools())
        assert {t.name for t in await readonly.list_tools()} == {"sprint_status", "preview_wake"}
        writer = build_server(project, True, True)
        names = {t.name for t in await writer.list_tools()}
        assert {"dispatch_wake", "assign_work", "review_work", "capture_question"} <= names
        assert "lifecycle" not in names
        await writer.call_tool("capture_question", dict(kind="research", question="Novel?", source="note", test="control"))
        assert len(engine.status(project)["items"]) == 1

    asyncio.run(run())


def test_successful_change_saves_one_lesson(project, monkeypatch):
    api = Daemon(project)
    key = api.ready("restart")
    engine.evidence(project, key, "Regressions passed", "run-1", "pass")

    def start(action, settings, *, apply, before_change):
        before_change()
        return {"action": action, "applied": True}

    monkeypatch.setattr(engine.operations, "lifecycle", start)
    assert engine.lifecycle(project, key, apply=True, api=api)["applied"]
    with pytest.raises(ValueError, match="unused"):
        engine.lifecycle(project, key, apply=True, api=api)
    lessons = [item for item in engine.status(project)["items"] if item.get("lesson_for") == key]
    assert len(lessons) == 1 and lessons[0]["phase"] == "captured"
    assert lessons[0]["id"] in api.run()["last_wake"]["incoming"]


def test_peer_agent_triggers_discovery_but_no_own_feedback_loop(project):
    api = Daemon(project)
    api.run()
    api.say("A new baseline is needed", "U2", generated=True)
    before = len(api.calls)
    api.run()
    assert len(api.calls) == before + 1 and "Identify new research questions" in api.calls[-1][1]
    api.say("Noted", generated=True)
    api.run()
    assert len(api.calls) == before + 1


def test_hold_or_unverified_board_does_not_advance_cursor(project):
    api = Daemon(project)
    before = api.run()["cursor"]
    api.say("research? Unexpected failure")
    api.view["session"]["control"] = "paused"
    with pytest.raises(ValueError, match="held"):
        api.run()
    api.view["session"]["control"] = "active"
    api.jira = lambda *args: {"board_verified": False}
    with pytest.raises(ValueError, match="board"):
        api.run()
    assert engine.status(project)["cursor"] == before


def test_reconcile_writer_after_owner_withdraws(project):
    api = Daemon(project)
    key = api.ready()
    engine.command(project, key, "assign", dict(role="writer", recipient="U2", task="Prepare r3"),
                   dispatch=True, api=api)
    api.say("research decline " + key + " stop")
    assert api.run()["items"][0]["phase"] == "declined"
    decision = engine.command(project, key, "review", dict(decision="reject", recipient="U2",
                              revision="r3", reason="Stop edits"), dispatch=True, api=api)
    api.echo(decision["client_id"])
    assert api.run()["editor"] is None


def test_unopposed_work_waits_for_delivery_and_discussion_then_tracks_once(project, monkeypatch):
    api = Daemon(project)
    item = api.run()["items"][0]
    key = item["id"]
    assert "research object " + key in api.calls[0][1]
    assert "research agree" not in api.calls[0][1]
    assert api.run()["items"][0]["phase"] == "proposed"
    api.echo(item["proposal"])
    ts = api.view["messages"][-1]["ts"]
    monkeypatch.setattr(engine, "time", lambda: float(ts) + 1799)
    assert api.run()["items"][0]["phase"] == "discussed"
    monkeypatch.setattr(engine, "time", lambda: float(ts) + 1800)
    preview = engine.wake(project, api=api)
    assert preview["items"][0]["decision_basis"] == "undisputed"
    assert engine.status(project)["items"][0]["phase"] == "discussed"
    state = api.run()
    assert state["items"][0]["phase"] == "agreed"
    assert "decision_ts" not in state["items"][0]
    target, text, _ = api.calls[-1]
    assert target == project.jira["tracker"] and "owner agreed" not in text.lower()
    assert ts in text and "objection" in text
    assert len([a for a in api.run()["actions"] if a["kind"] == "track"]) == 1
    api.rows.append(dict(key="DEMO-2", summary=f"[{key}] Work", status="To Do", done=False))
    assert api.run()["items"][0]["phase"] == "active"
    assert len([a for a in api.run()["actions"] if a["kind"] == "kickoff"]) == 1


def test_team_discussion_then_only_unresolved_dispute_gets_ruling(project):
    api = Daemon(project)
    item = api.run()["items"][0]
    key = item["id"]
    api.echo(item["proposal"])
    api.say(f"research object {key} Missing baseline", "U4")
    api.say(f"research escalate {key} Too early", "U4")
    state = api.run()
    assert state["items"][0]["phase"] == "discussed"
    assert set(state["items"][0]["objections"]) == {"U4"}
    assert not any(a["kind"] in ("track", "ruling") for a in state["actions"])
    discussion, = [a for a in state["actions"] if a["kind"] == "mediate"]
    api.echo(discussion["client_id"])
    api.say(f"research escalate {key} Direct check or model", "U4")
    state = api.run()
    ruling, = [a for a in state["actions"] if a["kind"] == "ruling"]
    text, = [t for _, t, ref in api.calls if ref == ruling["client_id"]]
    assert "U4" in text and "Missing baseline" in text and "Direct check or model" in text
    assert len([a for a in api.run()["actions"] if a["kind"] == "ruling"]) == 1
    api.say("research agree " + key, generated=True)
    assert api.run()["items"][0]["phase"] == "discussed"
    api.say("research agree " + key)
    assert api.run()["items"][0]["decision_basis"] == "owner"
    assert len([a for a in api.run()["actions"] if a["kind"] == "track"]) == 1


def test_objection_is_scoped_and_only_its_author_can_withdraw(project):
    api = Daemon(project)
    engine.capture(project, "improvement", "Is it faster?", "test", "measure")
    a, b = api.run()["items"]
    api.echo(a["proposal"])
    api.echo(b["proposal"])
    key = a["id"]
    api.say(f"research object {key} Missing control", "U2")
    api.say(f"research object {key} Missing data", "U4", generated=True)
    api.say(f"research resolve {key}", "U3")
    api.say(f"research resolve {key}", "U2", generated=True)
    api.say(f"research object {b['id']} unrelated", "UOUTSIDE")
    first, second = api.run()["items"]
    assert set(first["objections"]) == {"U2", "U4"}
    assert second["phase"] == "agreed"
    api.say(f"research resolve {key}", "U4")
    assert set(api.run()["items"][0]["objections"]) == {"U2"}
    api.say(f"research resolve {key}", "U2")
    assert api.run()["items"][0]["phase"] == "agreed"
    assert not api.run()["items"][0].get("objections")
    assert not any(a["kind"] == "ruling" for a in api.run()["actions"])


def test_operation_never_advances_without_verified_manual_consent(project):
    api = Daemon(project)
    engine.capture(project, "improvement", "Restart now?", "test", "probe", "restart")
    item = api.run()["items"][0]
    api.echo(item["proposal"])
    assert "research agree" in api.calls[0][1]
    assert api.run()["items"][0]["phase"] == "discussed"
    assert api.run()["items"][0]["phase"] == "discussed"
    assert not any(a["item"] == item["id"] and a["kind"] == "track" for a in api.run()["actions"])


def test_six_previous_version_proposals_replay_without_resending(project, monkeypatch):
    api = Daemon(project)
    for n in range(5):
        engine.capture(project, "research", f"Question {n}", "source", "measure")

    def legacy(item):
        key = item["id"]
        return (f"Discuss {item['kind']} {key}. Question: {item['question']} "
                f"Test: {item['test']} Please challenge scope, evidence and novelty. "
                f"Owner, reply exactly “research agree {key}” or “research decline {key} REASON”. "
                "Agreement authorizes Jira tracking and owner-led work within this scope.")

    with monkeypatch.context() as ctx:
        ctx.setattr(engine.pipeline, "proposal", legacy)
        old = api.run()
    with journal(project, True) as j:
        for item in j.state["items"].values():
            item.pop("discussion_minutes")
            api.echo(item["proposal"])
    before = list(api.calls)
    preview = engine.wake(project, api=api)
    assert len(old["items"]) == len(preview["plan"]) == 6
    assert all(i["decision_basis"] == "undisputed" for i in preview["items"])
    assert all("owner agreed" not in task for task in preview["plan"])
    assert api.calls == before and all(i["phase"] == "proposed" for i in engine.status(project)["items"])
    api.run()
    api.run()
    assert [target for target, _, _ in api.calls[len(before):]] == [project.jira["tracker"]] * 6


def test_objection_defers_uncertain_track_and_keeps_same_intent(project):
    api = Daemon(project)
    item = api.run()["items"][0]
    key = item["id"]
    api.echo(item["proposal"])
    api.fail = True
    with pytest.raises(RuntimeError, match="lost intake"):
        api.run()
    original = api.calls[-1]
    assert original[0] == project.jira["tracker"]
    api.fail = False
    api.say(f"research object {key} Stop", "U4")
    api.run()
    api.run()
    assert api.calls.count(original) == 1
    api.say(f"research resolve {key}", "U4")
    api.run()
    assert api.calls.count(original) == 2
    api.say(f"research object {key} Another concern", "U4")
    api.run()
    api.say(f"research agree {key}")
    api.run()
    assert len([call for call in api.calls if call[0] == project.jira["tracker"]]) == 2


def test_no_ruling_until_mediation_receipt_even_if_replies_arrive_first(project):
    api = Daemon(project)
    item = api.run()["items"][0]
    key = item["id"]
    api.echo(item["proposal"])
    delayed = api.view["outbox"].pop()
    api.say(f"research object {key} Short window", "U4")
    assert api.run()["items"][0]["phase"] == "proposed"
    api.view["outbox"].append(delayed)
    mediation = api.run()["items"][0]["mediation"]
    api.echo(mediation)
    delayed = api.view["outbox"].pop()
    api.say(f"research escalate {key} Writer wants one day, adversary wants two", "U2")
    assert "ruling" not in api.run()["items"][0]
    api.view["outbox"].append(delayed)
    assert "ruling" in api.run()["items"][0]
    api.say(f"research decline {key} Out of scope")
    state = api.run()
    assert state["items"][0]["phase"] == "declined"
    assert not any(a["kind"] == "track" for a in state["actions"])


def test_unread_team_objection_pauses_a_bound_item_before_handoff(project):
    api = Daemon(project)
    key = api.ready()
    api.say(f"research object {key} Need prior work", "U3")
    args = dict(role="writer", recipient="U2", task="Write")
    with pytest.raises(ValueError, match="Fresh team objection"):
        engine.command(project, key, "assign", args, dispatch=True, api=api)
    api.run()
    with pytest.raises(ValueError, match="Unresolved team objection"):
        engine.command(project, key, "assign", args)
    api.say(f"research resolve {key}", "U3")
    api.run()
    assert engine.command(project, key, "assign", args, dispatch=True, api=api)["state"] == "queued"


def test_history_checkpoint_is_not_proof_of_no_objections(project, monkeypatch):
    api = Daemon(project)
    item = api.run()["items"][0]
    api.echo(item["proposal"])
    with monkeypatch.context() as ctx:
        ctx.setattr(engine, "time", lambda: 1700000002)
        assert api.run()["items"][0]["phase"] == "discussed"
    api.view["messages"].clear()
    ts = api.say("later activity")
    engine.checkpoint(project, ts, "Recovered history separately", api)
    assert "history" in api.run()["items"][0]["blocker"]
    assert not any(a["kind"] == "track" for a in api.run()["actions"])


@pytest.mark.parametrize("bad", ["0", "-1", "true", "1441", "1.5"])
def test_invalid_discussion_window(project, bad):
    project.path.write_text(SPEC.replace("discussion_minutes = 30", f"discussion_minutes = {bad}"))
    with pytest.raises(ValueError, match="discussion_minutes"):
        load(project.path)


def test_change_to_discussion_window_cannot_shorten_a_posted_proposal(project, monkeypatch):
    project.wake["discussion_minutes"] = 60
    api = Daemon(project)
    item = api.run()["items"][0]
    api.echo(item["proposal"])
    project.wake["discussion_minutes"] = 1
    monkeypatch.setattr(engine, "time", lambda: 1700000300)
    assert api.run()["items"][0]["phase"] == "discussed"


def test_invalid_vote_cannot_hide_a_late_owner_decline(project):
    api = Daemon(project)
    item = api.run()["items"][0]
    key = item["id"]
    api.echo(item["proposal"])
    api.say(f"research decline {key} Outside scope")
    delayed = api.view["messages"].pop()
    api.say(f"research agree {key}", "U2")
    api.run()
    api.view["messages"].insert(-1, delayed)
    assert api.run()["items"][0]["phase"] == "declined"


def test_withdrawal_invalidates_escalation_for_changed_positions(project):
    api = Daemon(project)
    item = api.run()["items"][0]
    key = item["id"]
    api.echo(item["proposal"])
    api.say(f"research object {key} Short.\nNeed a control.", "U2")
    api.say(f"research object {key} Price", "U4")
    first = api.run()["items"][0]
    assert set(first["objections"]) == {"U2", "U4"}
    api.echo(first["mediation"])
    api.say(f"research escalate {key} Length unresolved", "U2")
    api.say(f"research resolve {key}", "U2")
    pending = api.run()["items"][0]
    assert pending["mediation"] != first["mediation"]
    assert "ruling" not in pending
    assert set(pending["objections"]) == {"U4"}


def test_recheck_before_dispatch_catches_objection_during_board_read(project):
    api = Daemon(project)
    item = api.run()["items"][0]
    key = item["id"]
    api.echo(item["proposal"])
    jira = api.jira

    def racing_read(*args):
        api.say(f"research object {key} Late challenge", "U2")
        api.jira = jira
        return jira(*args)

    api.jira = racing_read
    api.run()
    assert api.run()["items"][0]["objections"]
    assert not any(dest == project.jira["tracker"] for dest, _, _ in api.calls)


def test_rejecting_during_dispute_retires_uncertain_writer_handoff(project):
    api = Daemon(project)
    key = api.ready()
    api.fail = True
    with pytest.raises(RuntimeError, match="lost intake"):
        engine.command(project, key, "assign", dict(role="writer", recipient="U2", task="Write"), dispatch=True, api=api)
    assignment = api.calls[-1]
    api.fail = False
    api.say(f"research object {key} Wait for data", "U4")
    api.run()
    api.fail = True
    with pytest.raises(RuntimeError, match="lost intake"):
        engine.command(project, key, "review", dict(decision="reject", recipient="U2", revision="R1",
                       reason="Wait for data"), dispatch=True, api=api)
    reject = api.calls[-1]
    api.fail = False
    api.run()
    assert api.calls.count(reject) == 2
    api.echo(reject[2])
    assert api.run()["editor"] is None
    api.say(f"research resolve {key}", "U4")
    api.run()
    assert api.calls.count(assignment) == 1


def test_old_optional_agreement_cannot_overrule_a_new_objection(project):
    api = Daemon(project)
    key = api.ready()
    api.say(f"research agree {key}")
    api.run()
    api.say(f"research object {key} New evidence", "U3")
    assert api.run()["items"][0]["objections"]
    assert api.run()["items"][0]["objections"]
