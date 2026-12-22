"""Offline fixtures following Fridica control views and Jira Software Cloud."""
import json
import subprocess
from types import SimpleNamespace

import pytest

from fridica_research.supervisor import adapter as a

ROOT = "1700000000.000001"
POST, REPLY = "1700000000.000002", "1700000000.000003"
TARGET, UID = "#research:" + ROOT, "T1:C1:" + ROOT
OWNER = "U1"
SITE = "https://lab.atlassian.net"
SPRINT = SITE + "/issues/?jql=sprint%20%3D%207"
MARKER = "research-8b9123df"
STATUS = dict(owner=OWNER, observe_only=False, slack="connected", slack_catchup_gaps={})


def view():
    return {
        "session": {"id": UID, "key": dict(root_ts=ROOT, channel="C1", channel_name="research", workspace="T1"),
                    "control": "active", "driver": "parent"},
        "memory": {"charter": dict(author_is_owner=True, author=OWNER, root_ts=ROOT)},
        "messages": [
            dict(sender=OWNER, ts=ROOT, text="Research sprint", generated=False),
            dict(sender=OWNER, ts=POST, thread_ts=ROOT, text="Review " + MARKER, generated=True),
            dict(sender=OWNER, ts=REPLY, thread_ts=ROOT, text="Accept " + MARKER, generated=False),
        ],
        "outbox": [dict(state="sent", sent_ts=POST, session_id=UID, channel="C1",
                        thread_ts=ROOT, text="Review " + MARKER)],
    }


@pytest.mark.parametrize("change", [
    {"observe_only": True}, {"slack": "stopped"}, {"slack_catchup_gaps": {"C1": {}}}, {"owner": "U2"},
])
def test_refuse_unsafe_runtime(change):
    with pytest.raises(a.AdapterError):
        a.check_status({**STATUS, **change}, OWNER)


def test_distinct_writer_and_tracker_threads():
    v = view()
    a.check_thread(v, UID, OWNER, tracker=True)
    v["memory"]["charter"].update(author="U2", author_is_owner=False)
    a.check_thread(v, TARGET, OWNER)
    with pytest.raises(a.AdapterError, match="owner-started"):
        a.check_thread(v, TARGET, OWNER, tracker=True)
    for target in ("#research", "#else:" + ROOT, "#research:" + REPLY, "T2:C1:" + ROOT):
        with pytest.raises(a.AdapterError):
            a.check_thread(v, target, OWNER)


def test_unread_and_window_gap():
    v = view()
    v["messages"] = v["messages"][1:][::-1]
    assert [m["ts"] for m in a.unread(v)] == [POST, REPLY]
    assert a.unread(v, REPLY) == []
    assert [m["ts"] for m in a.unread(v, POST)] == [REPLY]
    with pytest.raises(a.AdapterError, match="gap"):
        a.unread(v, ROOT)
    v["messages"][0]["thread_ts"] = POST
    with pytest.raises(a.AdapterError, match="wrong Slack thread"):
        a.unread(v, POST)


def test_intake_and_owner_generated_messages_are_not_agreement():
    v = view()
    assert a.delivery(v, MARKER, OWNER) == POST
    assert a.delivery(v, MARKER[:-1], OWNER) == ""
    assert a.owner_reply(v, OWNER, REPLY, POST) == "Accept " + MARKER
    for user, stamp, after in [(OWNER, POST, ROOT), ("U2", REPLY, POST), (OWNER, REPLY, REPLY)]:
        with pytest.raises(a.AdapterError):
            a.owner_reply(v, user, stamp, after)
    v["messages"][1]["generated"] = False
    with pytest.raises(a.AdapterError):
        a.owner_reply(v, OWNER, POST, ROOT)  # outbox evidence still disproves manual origin
    assert a.delivery(v, MARKER, OWNER) == ""


@pytest.mark.parametrize("change", [
    {"state": "queued"}, {"state": "ambiguous"}, {"session_id": "T2:C1:" + ROOT},
    {"sent_ts": REPLY}, {"sent_ts": "1700000000.000004"}, {"channel": "C2"},
])
def test_delivery_requires_unambiguous_matching_echo(change):
    v = view()
    v["outbox"][0].update(change)
    assert a.delivery(v, MARKER, OWNER) == ""


def test_cli_uses_canonical_thread_and_literal_argv(monkeypatch):
    text = "--restart $(should not run)"
    calls = []
    v = view()
    receipt = dict(id=UID, client_id=MARKER, queued=True, instruction_id=431)

    def run(argv, **kwargs):
        assert "shell" not in kwargs
        calls.append(argv)
        kwargs["stdout"].write(json.dumps({"status": STATUS, "threads": v, "instruct": receipt}[argv[1]]).encode())

    monkeypatch.setattr(subprocess, "run", run)
    cli = a.Adapter(dict(owner=OWNER, config="/private/sample.toml"))
    assert cli.instruct(TARGET, text, MARKER) == receipt
    assert calls[-1] == ["fridica", "instruct", "--config", "/private/sample.toml",
                         "--client-id", MARKER, "--", UID, text]
    receipt["client_id"] = "wrong-receipt"
    with pytest.raises(a.AdapterError, match="Uncertain"):
        cli.instruct(TARGET, text, MARKER)
    v["session"]["control"] = "paused"
    with pytest.raises(a.AdapterError, match="held"):
        cli.instruct(TARGET, text, MARKER)
    assert calls[-1][1] == "threads"


def test_cli_errors_are_bounded_and_redacted(monkeypatch):
    monkeypatch.setattr(a, "_LIMIT", 12)
    with pytest.raises(a.AdapterError, match="size limit"):
        a._object(b"*" * 13, "status")
    with pytest.raises(a.AdapterError, match="Invalid JSON"):
        a._object(b"broken", "status")

    def run(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, timeout=10, stderr=b"private detail")

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(a.AdapterError, match="TimeoutExpired") as error:
        a.Adapter({}).status()
    assert "private" not in str(error.value)


def issue(number, state="indeterminate"):
    return dict(key=f"LAB-{number}", fields=dict(
        summary=f"Check {number}", status=dict(name="Review", statusCategory={"key": state}),
        assignee={"displayName": "Lin"}))


@pytest.fixture
def watch(monkeypatch):
    client = a.Adapter(dict(jira_site=SITE, owner=OWNER))
    binding = dict(sprint=SPRINT, watch={"sprint": SPRINT})
    report = dict(sprint=SPRINT, open=1, in_progress=1, done=False, progress=[], stalled=[], issues=[{"key": "LAB-1"}])

    def run(*args):
        assert args in [("watch", TARGET), ("watch", TARGET, "--check")]
        return report if "--check" in args else binding

    monkeypatch.setattr(client, "_run", run)
    return client, binding, report


def board():
    return {"board": {"id": 9, "location": {"projectKey": "LAB"}},
            "resolvedSprint": {"id": 7, "state": "active"},
            "sprintMetrics": {"totalIssues": 2, "doneIssues": 1},
            "issues": [issue(1), issue(2, "done")]}


def test_board_read_via_native_mcp(monkeypatch, watch):
    from contextlib import asynccontextmanager
    mcp = pytest.importorskip("mcp")
    from mcp.client import stdio

    @asynccontextmanager
    async def transport(server, errlog):
        assert server.command == "fridica" and server.args == ["jira-mcp", "--read-only"]
        assert "UNRELATED_TOKEN" not in server.env
        yield (None, None)

    class Session:
        async def initialize(self):
            pass

        async def call_tool(self, name, params):
            assert name == "getJiraBoardSprintData"
            assert params == dict(boardId=9, sprintId=7, includeIssues=True, projectKeyOrId="LAB", cloudId=SITE)
            text = json.dumps({"data": board()})
            return SimpleNamespace(isError=False, structuredContent=None,
                                   content=[SimpleNamespace(type="text", text=text)])

    @asynccontextmanager
    async def session(*streams):
        yield Session()

    monkeypatch.setenv("UNRELATED_TOKEN", "private")
    monkeypatch.setattr(stdio, "stdio_client", transport)
    monkeypatch.setattr(mcp, "ClientSession", session)
    report = watch[0].jira(TARGET, "LAB", 9, 7)
    assert report["board_verified"] and report["sprint_id"] == 7 and report["board"] == 9
    assert [i["summary"] for i in report["issues"]] == ["Check 1", "Check 2"]
    assert report["standing"] == [{"key": "LAB-1"}]


@pytest.mark.parametrize("changes", [
    {"issues": []}, {"issues": [issue(1)]}, {"issues": [issue(1), issue(1)]},
    {"issues": [issue(2), issue(3, "done")]}, {"sprintMetrics": dict(totalIssues=2, doneIssues=0)},
    {"issues": [issue(1), {"key": "OTHER-1"}]}, {"resolvedSprint": dict(id=7, state="closed")},
    {"resolvedSprint": dict(id=8, state="active")}, {"board": dict(id=9, location={"projectKey": "OTHER"})},
    {"board": dict(id=99, location={"projectKey": "LAB"})}, {"resolvedSprint": None},
])
def test_incomplete_or_conflicting_board(monkeypatch, watch, changes):
    async def probe(*args):
        return {**board(), **changes}
    monkeypatch.setattr(a, "_read_board", probe)
    with pytest.raises(a.AdapterError):
        watch[0].jira(TARGET, "LAB", 9, 7)


def test_refuse_wrong_watch_and_tenant_before_auth(monkeypatch, watch):
    client, binding, report = watch
    binding["watch"]["paused"] = True
    with pytest.raises(a.AdapterError, match="paused"):
        client.jira(TARGET, "LAB", 9, 7)
    binding["watch"]["paused"] = None
    with pytest.raises(a.AdapterError, match="Mismatched"):
        client.jira(TARGET, "LAB", 9, 8)
    report["sprint"] = SPRINT.replace("lab.", "other.")
    with pytest.raises(a.AdapterError, match="mismatched"):
        client.jira(TARGET, "LAB", 9, 7)
    report["sprint"] = SPRINT
    client.site = "https://lab.atlassian.net.evil.test"
    with pytest.raises(a.AdapterError, match="jira_site"):
        client.jira(TARGET, "LAB", 9, 7)


def test_agreement_of_watch_and_board_is_required(monkeypatch, watch):
    async def probe(*args):
        return board()

    monkeypatch.setattr(a, "_read_board", probe)
    client, _, report = watch
    assert client.jira(TARGET, "LAB", 9, 7)["board_verified"]
    report["open"] = 2
    with pytest.raises(a.AdapterError, match="disagree"):
        client.jira(TARGET, "LAB", 9, 7)


def test_empty_sprint_is_a_valid_start_only_with_explicit_zero_evidence(monkeypatch, watch):
    async def probe(*args):
        return {**board(), "issues": [], "sprintMetrics": {"totalIssues": 0, "doneIssues": 0}}

    monkeypatch.setattr(a, "_read_board", probe)
    client, _, report = watch
    report.update(open=0, in_progress=0, issues=[])
    assert client.jira(TARGET, "LAB", 9, 7)["issues"] == []
    for change in (dict(done=True), dict(in_progress=1), dict(open=1)):
        report.update(open=0, in_progress=0, done=False)
        report.update(change)
        with pytest.raises(a.AdapterError):
            client.jira(TARGET, "LAB", 9, 7)


def test_preflight_catches_changed_tracker(monkeypatch, watch):
    async def probe(*args):
        return board()

    monkeypatch.setattr(a, "_read_board", probe)
    client, _, _ = watch
    client.jira(TARGET, "LAB", 9, 7)
    monkeypatch.setattr(client, "status", lambda: STATUS)
    v = view()
    v["session"]["context"] = dict(jira_sprint=SPRINT, jira_watch={"paused": True})
    monkeypatch.setattr(client, "thread", lambda target: v)
    with pytest.raises(a.AdapterError, match="tracking changed"):
        client.instruct(TARGET, "Try", MARKER)
