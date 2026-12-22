"""Local fixtures. No installed unit, daemon, project or token is needed."""

import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess

import pytest

from fridica_research.supervisor import operations as ops


def test_schedule_and_packaged_script(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    project = tmp_path / "paper $a %u.toml"
    project.touch()
    tool = tmp_path / "fake cli"
    tool.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\n')
    tool.chmod(0o700)
    settings = {"executable": str(tool)}
    preview = ops.schedule(project, settings)
    assert not Path(preview["directory"]).exists()
    assert preview["unit"] != ops.schedule(tmp_path / "other.toml", settings)["unit"]
    installed = ops.schedule(project, settings, install=True)
    root = Path(installed["directory"])
    assert sorted(p.suffix for p in root.iterdir()) == [".service", ".timer"]
    timer = root / installed["unit"]
    assert "01,09,17:00:00 America/New_York" in timer.read_text()
    assert "paper $$a %%u.toml" in timer.with_suffix(".service").read_text()
    assert installed == ops.schedule(project, settings, install=True)
    with pytest.raises(RuntimeError, match="overwrite"):
        ops.schedule(project, dict(settings, hours=[4, 12, 20]), install=True)
    script = Path(ops.__file__).parent / "resources/scripts/wake.sh"
    result = subprocess.check_output(["bash", script, tool, project], text=True)
    assert result.splitlines() == ["sprint", "-p", str(project), "wake", "--dispatch"]


@pytest.mark.parametrize("invalid", [
    {"hours": []}, {"hours": [1, 1]}, {"hours": [24]}, {"hours": [False]},
    {"timezone": "nowhere/X"}, {"timezone": "UTC\n[Install]"}, {"executable": "/foo\nExecStart="},
])
def test_invalid_timer(tmp_path, invalid):
    with pytest.raises(ValueError):
        ops.schedule(tmp_path / "p.toml", invalid)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    config = tmp_path / "config.toml"
    staged = tmp_path / "proposed.toml"
    config.write_text('[owner]\nslack_user="U1"\n[state]\npath="state.sqlite3"\n[parent]\nmodel="one"\n')
    staged.write_text(config.read_text().replace("one", "two"))
    (tmp_path / "state.lock").touch()
    with sqlite3.connect(tmp_path / "state.sqlite3") as c:
        c.executescript("CREATE TABLE thread_inbox(state); CREATE TABLE outbox(state);")
    c.close()
    settings = dict(owner="U1", config=str(config), service="fridica.service",
                    staged_config=str(staged), staged_sha256=hashlib.sha256(staged.read_bytes()).hexdigest())
    state = {"running": True, "events": [], "overrides": {}}

    def fake(binary, cmd, *args, timeout=None):
        if binary == "systemctl":
            assert cmd == "--user" and args[1] == settings["service"]
            state["events"].append(args[0])
            if args[0] == "start":
                assert not state["running"]
                if state.get("rejected") == config.read_text():
                    raise RuntimeError("Staged startup failed")
                state["running"] = True
            else:
                assert args[0] == "stop" and state["running"]
                state["running"] = False
            return ""
        assert args[0] == "--config"
        fingerprint = hashlib.sha256(Path(args[1]).read_bytes()).hexdigest()
        if cmd == "start":
            assert args[-1] == "--check-ready"
            state["events"].append("ready")
            return json.dumps(dict(startup_checks_passed=True, config_fingerprint=fingerprint))
        assert cmd == "status" and state["running"] and args[1] == str(config)
        state["events"].append("status")
        view = dict(owner="U1", observe_only=False, config=dict(path=str(config), fingerprint=fingerprint),
                    slack="connected", slack_catchup_gaps={}, running_jobs=0, queued_jobs=0,
                    pending_approvals=0, problem_posts=0)
        if state.get("disconnected") == config.read_text():
            view["slack"] = "disconnected"
        return json.dumps(view | state["overrides"])

    monkeypatch.setattr(ops.sys, "platform", "linux")
    monkeypatch.setattr(ops, "_run", fake)
    monkeypatch.setattr(ops.time, "sleep", lambda t: None)
    monkeypatch.setattr(ops._Host, "pid", lambda h: int(state["running"]))
    return settings, state, config, staged


def test_lifecycle_uses_readiness_stops_once_and_verifies(setup):
    settings, state, config, staged = setup
    assert not ops.lifecycle("restart", settings)["applied"]
    assert not state["events"]
    assert ops.lifecycle("restart", settings, apply=True)["applied"]
    assert state["events"] == ["ready", "status", "stop", "start", "status"]
    with pytest.raises(RuntimeError, match="already active"):
        ops.lifecycle("start", settings, apply=True)
    ops.lifecycle("stop", settings, apply=True)
    assert not state["running"]
    ops.lifecycle("start", settings, apply=True)
    assert state["running"]


@pytest.mark.parametrize("changes", [
    {"owner": "U2"}, {"observe_only": True}, {"slack_catchup_gaps": {"X": 1}},
    {"config": {}}, {"running_jobs": 1}, {"queued_jobs": 1}, {"problem_posts": 1}, {"pending_approvals": 1},
])
def test_no_stop_while_busy_or_identity_differs(setup, changes):
    settings, state, *_ = setup
    state["overrides"] = changes
    with pytest.raises(RuntimeError):
        ops.lifecycle("restart", settings, apply=True)
    assert "stop" not in state["events"]


@pytest.mark.parametrize("table", ["outbox", "thread_inbox"])
def test_unsettled_work_blocks_stop(setup, table):
    settings, state, config, _ = setup
    with sqlite3.connect(config.parent / "state.sqlite3") as c:
        c.execute(f"INSERT INTO {table} VALUES ('pending')")
    c.close()
    with pytest.raises(RuntimeError, match="unfinished"):
        ops.lifecycle("stop", settings, apply=True)
    assert "stop" not in state["events"]


def test_reconfigure_with_backup(setup):
    settings, state, config, staged = setup
    original = config.read_bytes()
    done = ops.lifecycle("reconfigure", settings, apply=True)
    assert Path(done["backup"]).read_bytes() == original
    assert config.read_bytes() == staged.read_bytes()
    assert done["fingerprint"] == settings["staged_sha256"]
    assert state["events"] == ["ready", "ready", "status", "status", "stop", "start", "status"]


@pytest.mark.parametrize("failure", ["rejected", "disconnected"])
def test_failed_reconfigure_restores_running_original(setup, failure):
    settings, state, config, staged = setup
    original = config.read_bytes()
    state[failure] = staged.read_text()
    with pytest.raises(RuntimeError, match="restored"):
        ops.lifecycle("reconfigure", settings, apply=True)
    assert config.read_bytes() == original
    assert state["running"] and state["events"].count("start") == 2


def test_reconfigure_rejects_changed_bytes_or_identity(setup):
    settings, state, config, staged = setup
    staged.write_text(staged.read_text().replace("state.sqlite3", "other.sqlite3"))
    with pytest.raises(ValueError, match="SHA-256"):
        ops.lifecycle("reconfigure", settings, apply=True)
    settings["staged_sha256"] = hashlib.sha256(staged.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="bindings"):
        ops.lifecycle("reconfigure", settings, apply=True)
    assert "stop" not in state["events"]


def test_wrong_target_cannot_be_stopped(monkeypatch):
    host = ops._Host(dict(owner="U1", config="/tmp/demo", service="fridica.service"))
    monkeypatch.setattr(ops, "_run", lambda *a: "LoadState=loaded\nActiveState=active\nMainPID=1\nExecStart=wrong")
    with pytest.raises(RuntimeError, match="ExecStart"):
        host.pid()
    host = ops._Host(dict(owner="U1", config="/tmp/demo", pane="%12"))
    monkeypatch.setattr(ops, "_run", lambda *a: "%12 1 0 123")
    with pytest.raises(RuntimeError, match="detached"):
        host.pid()


@pytest.mark.parametrize("launcher", ["service", "pane"])
def test_launcher_verifies_running_process_before_restart(tmp_path, monkeypatch, launcher):
    """Fake both Linux process metadata and the local manager. Never signal a real process."""
    binary = tmp_path / "fridica"
    binary.touch()
    config = tmp_path / "name with spaces.toml"
    config.write_bytes(b"trusted")
    settings = dict(owner="U1", config=str(config), binary=str(binary))
    settings.update({"service": "fridica.service"} if launcher == "service" else {"pane": "%12"})
    host = ops._Host(settings)
    host.db = tmp_path / "state.sqlite3"
    (tmp_path / "state.lock").touch()
    shell = tmp_path / "1001"
    (shell / "task/1001").mkdir(parents=True)
    (shell / "exe").symlink_to(tmp_path / "bash")
    children = shell / "task/1001/children"
    children.write_text("2001")
    proc = tmp_path / "2001"
    proc.mkdir()
    (proc / "exe").symlink_to(binary)
    (proc / "cmdline").write_bytes(b"fridica\x00start\x00--config\x00" + str(config).encode() + b"\x00")
    monkeypatch.setattr(ops, "_PROC", tmp_path)
    monkeypatch.setattr(ops.time, "sleep", lambda t: None)
    statuses = []
    monkeypatch.setattr(host, "status", lambda data, idle=False, rollback=False: statuses.append((data, idle)))
    monkeypatch.setattr(ops.os, "pidfd_open", lambda pid: ops.os.open(ops.os.devnull, ops.os.O_RDONLY), raising=False)
    signals = []

    def interrupt(fd, sig):
        signals.append(sig)
        children.write_text("")

    monkeypatch.setattr(ops.signal, "pidfd_send_signal", interrupt, raising=False)
    typed = []

    def fake(*args, **kw):
        if launcher == "service":
            assert args[:2] == ("systemctl", "--user")
            if args[2] == "show":
                state = "active" if children.read_text() else "inactive"
                return (f"LoadState=loaded\nActiveState={state}\nMainPID={children.read_text() or 0}\n"
                        f"ExecStart={{ path={binary} ; argv[]={' '.join(host.argv)} ; ignore_errors=no }}")
            assert args[2] in ("start", "stop")
            children.write_text("2001" if args[2] == "start" else "")
        else:
            assert args[0] == "tmux"
            if args[1] == "display-message":
                return "%12 0 0 1001"
            assert args[1:4] == ("send-keys", "-t", "%12")
            if args[-1] == "Enter":
                children.write_text("2001")
            elif "-l" in args:
                typed.append(ops.shlex.split(args[-1]))

    monkeypatch.setattr(ops, "_run", fake)
    host.stop(b"trusted")
    assert not host.pid()
    host.start(b"trusted")
    assert host.pid() == 2001
    assert statuses == [(b"trusted", True), (b"trusted", False)]
    if launcher == "pane":
        assert signals == [ops.signal.SIGINT]
        assert typed == [host.argv]
    (proc / "cmdline").write_bytes(b"fridica\x00start\x00--observe-only\x00")
    with pytest.raises(RuntimeError, match="arguments"):
        host.stop(b"trusted")


@pytest.mark.parametrize("action", ["start", "stop", "restart", "reconfigure"])
def test_single_attempt_is_recorded_after_preflight(setup, action):
    settings, state, *_ = setup
    state["running"] = action != "start"
    events = state["events"]

    def record():
        events.append("authorize")

    ops.lifecycle(action, settings, before_change=record)
    assert not events
    ops.lifecycle(action, settings, apply=True, before_change=record)
    assert events.count("authorize") == 1
    assert events[events.index("authorize") + 1] == ("start" if action == "start" else "stop")


def test_attempt_guard_failure_prevents_the_effect(setup):
    settings, state, *_ = setup

    def refuse():
        raise RuntimeError("journal unavailable")

    with pytest.raises(RuntimeError, match="journal unavailable"):
        ops.lifecycle("restart", settings, apply=True, before_change=refuse)
    state["overrides"]["pending_approvals"] = 1
    with pytest.raises(RuntimeError, match="open jobs"):
        ops.lifecycle("restart", settings, apply=True, before_change=refuse)
    assert "stop" not in state["events"]
