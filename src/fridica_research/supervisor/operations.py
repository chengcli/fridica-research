"""Local wake units and guarded Fridica lifecycle operations on a trusted host."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import tomllib
from contextlib import closing
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_PROC = Path("/proc")


def _absolute(value, name):
    if isinstance(value, str) and value and not any(ord(c) < 32 for c in value):
        path = Path(value).expanduser()
        if path.is_absolute():
            return path
    raise ValueError(f"{name} must be an absolute path")


def _unit_arg(path):
    # systemd performs specifier and variable substitution even inside quotes.
    return json.dumps(str(path).replace("%", "%%").replace("$", "$$"), ensure_ascii=False)


def schedule(project: Path, settings: dict, *, install: bool = False) -> dict:
    """Render a per-project timer. Installation writes files without activating them."""
    project = _absolute(str(project.resolve()), "project")
    hours = settings.get("hours", [1, 9, 17])
    if (not isinstance(hours, list) or not hours or
            any(type(h) is not int or not 0 <= h <= 23 for h in hours) or len(set(hours)) != len(hours)):
        raise ValueError("wake.hours must contain distinct integer hours from 0 to 23")
    zone = settings.get("timezone", "America/New_York")
    if not isinstance(zone, str) or not re.fullmatch(r"[a-zA-Z0-9._+/-]+", zone):
        raise ValueError("Invalid wake.timezone")
    try:
        ZoneInfo(zone)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise ValueError("Unknown wake.timezone") from exc

    default = shutil.which("fridica-research") or str(Path(sys.executable).with_name("fridica-research"))
    exe = _absolute(settings.get("executable", default), "wake.executable")
    script = Path(__file__).resolve().parent / "resources/scripts/wake.sh"
    name = "fridica-research-" + hashlib.sha256(os.fsencode(project)).hexdigest()[:16]
    command = " ".join(map(_unit_arg, (script, exe, project)))
    times = ",".join(f"{hour:02d}" for hour in sorted(hours))
    service = (
        "[Unit]\nDescription=Fridica research round\nAfter=network-online.target\n\n"
        "[Service]\nType=oneshot\nUMask=0077\n"
        f"ExecStart=/bin/bash {command}\n"
    )
    timer = (
        "[Unit]\nDescription=Fridica research wake\n\n[Timer]\n"
        f"OnCalendar=*-*-* {times}:00:00 {zone}\nPersistent=true\n"
        f"Unit={name}.service\n\n[Install]\nWantedBy=timers.target\n"
    )
    root = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd/user"
    files = {root / f"{name}.service": service, root / f"{name}.timer": timer}
    if install:
        if not (exe.is_file() and os.access(exe, os.X_OK) and script.is_file() and project.is_file()):
            raise ValueError("Install the research CLI and supply an existing project first")
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        for path, body in files.items():
            if path.is_symlink() or (path.exists() and path.read_text() != body):
                raise RuntimeError(f"Refusing to overwrite an existing unit at {path}")
        for path, body in files.items():
            if not path.exists():
                with path.open("x") as handle:
                    os.fchmod(handle.fileno(), 0o600)
                    handle.write(body)
    return {"unit": f"{name}.timer", "directory": str(root), "service": service,
            "timer": timer, "installed": install}


def _run(*argv, timeout=30):
    """Never echo daemon stderr, credentials or raw config on failure."""
    try:
        return subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=timeout, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"{Path(argv[0]).name} {argv[1]} failed ({type(exc).__name__})") from exc


def _report(*args):
    output = _run(*args, timeout=180 if "--check-ready" in args else 10)
    try:
        result = json.loads(output)
        if isinstance(result, dict):
            return result
    except ValueError:
        pass
    raise RuntimeError("Unexpected Fridica response")


def _config(path, owner):
    if path.is_symlink() or not path.is_file() or path.stat().st_uid != os.getuid():
        raise ValueError("Expected an owned regular config file")
    raw = path.read_bytes()
    config = tomllib.loads(raw.decode())
    if not isinstance(config.get("owner"), dict) or config["owner"].get("slack_user") != owner:
        raise ValueError("Config owner does not match the approved owner")
    if not isinstance(config.get("state", {}), dict) or not isinstance(config.get("state", {}).get("path", ""), str):
        raise ValueError("Invalid Fridica state path")
    return raw, config


def _check_idle(db):
    try:
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, timeout=2)) as conn:
            busy, sending = conn.execute(
                "SELECT EXISTS(SELECT 1 FROM thread_inbox WHERE state IN ('processing','pending')), "
                "EXISTS(SELECT 1 FROM outbox WHERE state IN ('sending','pending'))"
            ).fetchone()
    except sqlite3.Error as exc:
        raise RuntimeError("Cannot establish Fridica inbox and outbox quiescence") from exc
    if busy or sending:
        raise RuntimeError("Fridica has unfinished inbox work or unsettled sends")


def _atomic(path, before, after):
    """Do not overwrite another edit or put a partial config in the daemon's path."""
    f = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(f.name)
    try:
        with f:
            f.write(after)
            f.flush()
            os.fsync(f.fileno())
        if path.is_symlink() or path.read_bytes() != before:
            raise RuntimeError("Config changed concurrently")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _hash(data):
    return hashlib.sha256(data).hexdigest()


class _Host:
    """Only a direct user service or a dedicated detached Linux tmux pane."""

    def __init__(self, settings):
        self.path = _absolute(settings.get("config"), "runtime.config")
        self.owner = settings.get("owner")
        if not isinstance(self.owner, str) or not self.owner.strip():
            raise ValueError("Missing runtime.owner")
        self.service, self.pane = settings.get("service"), settings.get("pane")
        if bool(self.service) == bool(self.pane):
            raise ValueError("Choose exactly one runtime.service or runtime.pane")
        if self.service and not re.fullmatch(r"fridica(?:[-@][a-zA-Z0-9_.-]+)?\.service", str(self.service)):
            raise ValueError("Expected a Fridica user service name")
        if self.pane and not re.fullmatch(r"%[0-9]+", str(self.pane)):
            raise ValueError("Expected a tmux pane ID such as %3")
        binary = settings.get("binary", "fridica")
        self.binary = (shutil.which("fridica") or "fridica") if binary == "fridica" else str(_absolute(binary, "runtime.binary"))
        self.argv = [self.binary, "start", "--config", str(self.path)]
        self.shell = None

    def ready(self, path, raw):
        report = _report(self.binary, "start", "--config", str(path), "--check-ready")
        if report.get("startup_checks_passed") is not True or report.get("config_fingerprint") != _hash(raw):
            raise RuntimeError("Startup preflight or configuration fingerprint check failed")

    def status(self, raw, *, idle=False, rollback=False):
        report = _report(self.binary, "status", "--config", str(self.path))
        if (report.get("owner") != self.owner or report.get("observe_only") is not False
                or report.get("config") != {"path": str(self.path), "fingerprint": _hash(raw)}):
            raise RuntimeError("Unexpected owner, mode or config")
        if not rollback and (report.get("slack") != "connected" or report.get("slack_catchup_gaps") != {}):
            raise RuntimeError("Slack disconnected or catch-up gap present")
        if idle:
            if any(report.get(k) != 0 for k in ("queued_jobs", "running_jobs", "pending_approvals", "problem_posts")):
                raise RuntimeError("Fridica has open jobs, approvals or posts")
            _check_idle(self.db)

    def pid(self):
        if self.service:
            output = _run("systemctl", "--user", "show", self.service,
                          "--property=MainPID,ActiveState,ExecStart,LoadState")
            info = dict(line.split("=", 1) for line in output.splitlines() if "=" in line)
            if (info.get("LoadState") != "loaded" or info.get("ActiveState") not in ("inactive", "failed", "active")
                    or f"path={self.binary} ; argv[]={' '.join(self.argv)} ;" not in info.get("ExecStart", "")):
                raise RuntimeError("Expected a stable Fridica user service with matching ExecStart")
            pid = int(info.get("MainPID", "-1"))
            if pid < 0 or bool(pid) != (info["ActiveState"] == "active"):
                raise RuntimeError("Service is changing state")
        else:
            info = _run("tmux", "display-message", "-p", "-t", self.pane,
                        "#{pane_id} #{session_attached} #{pane_in_mode} #{pane_pid}").split()
            if len(info) != 4 or info[:3] != [self.pane, "0", "0"] or not info[3].isdigit():
                raise RuntimeError("Expected a dedicated detached tmux pane")
            shell = _PROC / info[3]
            if (self.shell not in (None, shell) or shell.stat().st_uid != os.getuid()
                    or (shell / "exe").resolve().name not in ("bash", "zsh")):
                raise RuntimeError("Unexpected tmux shell")
            self.shell = shell
            children = (shell / "task" / info[3] / "children").read_text().split()
            if len(children) > 1:
                raise RuntimeError("Other processes in tmux pane")
            pid = int(children[0]) if children else 0
        if pid:
            proc = _PROC / str(pid)
            argv = os.fsdecode((proc / "cmdline").read_bytes()).rstrip("\0").split("\0")
            default = self.path == Path.home() / ".config/fridica/config.toml"
            if (proc.stat().st_uid != os.getuid() or not (proc / "exe").samefile(self.binary)
                    or (argv[1:] != self.argv[1:] and not (default and argv[1:] == ["start"]))):
                raise RuntimeError("Unexpected daemon executable or arguments")
        return pid

    def stop(self, raw, before_change=None, *, rollback=False):
        pid = self.pid()
        if not pid:
            raise RuntimeError("No managed daemon to stop")
        self.status(raw, idle=True, rollback=rollback)
        if self.service:
            if self.pid() != pid:
                raise RuntimeError("Service changed before shutdown")
            if before_change:
                before_change()
            _run("systemctl", "--user", "stop", self.service, timeout=200)
        else:
            fd = os.pidfd_open(pid)
            try:
                if self.pid() != pid:
                    raise RuntimeError("Daemon changed before shutdown")
                if before_change:
                    before_change()
                signal.pidfd_send_signal(fd, signal.SIGINT)
            finally:
                os.close(fd)
        for _ in range(90):
            try:
                if not self.pid():
                    return
            except FileNotFoundError:
                # The shell may still be reaping the child.
                pass
            time.sleep(1)
        raise RuntimeError("Could not confirm a graceful stop")

    def start(self, raw, before_change=None):
        if self.pid() or self.path.read_bytes() != raw:
            raise RuntimeError("Daemon already active or config changed")
        # The native daemon holds this exclusive lock for its lifetime.
        with self.db.with_suffix(".lock").open("rb") as guard:
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if before_change:
            before_change()
        if self.service:
            _run("systemctl", "--user", "start", self.service, timeout=180)
        else:
            _run("tmux", "send-keys", "-t", self.pane, "C-c")
            if self.pid():
                raise RuntimeError("Pane no longer idle")
            _run("tmux", "send-keys", "-t", self.pane, "-l", shlex.join(self.argv))
            _run("tmux", "send-keys", "-t", self.pane, "Enter")
        for _ in range(60):
            time.sleep(1)
            try:
                if self.pid():
                    self.status(raw)
                    return
            except (RuntimeError, FileNotFoundError):
                continue
        raise RuntimeError("Could not verify daemon identity and Slack health after startup")


def lifecycle(action: str, settings: dict, *, apply: bool = False, before_change=None) -> dict:
    """Check the target, then call before_change() once just before the first daemon effect."""
    if action not in ("start", "stop", "restart", "reconfigure"):
        raise ValueError("Expected start, stop, restart or reconfigure")
    host = _Host(settings)
    result = {"action": action, "target": host.service or host.pane, "applied": False}
    staged = None
    if action == "reconfigure":
        staged = _absolute(settings.get("staged_config"), "runtime.staged_config")
        if staged == host.path or staged.parent != host.path.parent:
            raise ValueError("Stage a separate file in the active config directory")
    if not apply:
        return result
    if not sys.platform.startswith("linux"):
        raise RuntimeError("Lifecycle control requires a local Linux host")
    if host.pane and not (hasattr(os, "pidfd_open") and hasattr(signal, "pidfd_send_signal")):
        raise RuntimeError("tmux control requires Linux process descriptor support")

    lock = host.path.with_name(f".{host.path.name}.edit.lock")
    with os.fdopen(os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old, current = _config(host.path, host.owner)
        db = Path(current.get("state", {}).get("path", "~/.local/state/fridica/state.sqlite3")).expanduser()
        host.db = (host.path.parent / db).resolve()
        if action != "stop":
            host.ready(host.path, old)
        if staged:
            new, candidate = _config(staged, host.owner)
            if settings.get("staged_sha256") != _hash(new):
                raise ValueError("Staged config differs from approved SHA-256")
            if any(current.get(k) != candidate.get(k) for k in ("owner", "slack", "state")):
                raise ValueError("Cannot change owner, Slack or state bindings")
            if new == old:
                raise ValueError("No configuration change")
            host.ready(staged, new)
            host.status(old, idle=True)
            with tempfile.NamedTemporaryFile(dir=host.path.parent, prefix=".fridica-backup-", delete=False) as backup:
                backup.write(old)
                backup.flush()
                os.fsync(backup.fileno())
                result["backup"] = backup.name
        if action == "start":
            host.start(old, before_change)
        else:
            host.stop(old, before_change)
        if staged:
            try:
                if staged.read_bytes() != new:
                    raise RuntimeError("Staged config changed during shutdown")
                _atomic(host.path, old, new)
                host.start(new)
            except (OSError, RuntimeError, ValueError) as error:
                try:
                    if host.pid():
                        host.stop(new, rollback=True)
                    if host.path.read_bytes() != old:
                        _atomic(host.path, new, old)
                    host.start(old)
                except (OSError, RuntimeError, ValueError) as rollback:
                    raise RuntimeError(f"Manual recovery required. Private backup at {backup.name}") from rollback
                raise RuntimeError("Reconfiguration failed. Original config and service restored") from error
        elif action == "restart":
            host.start(old)
        result.update(applied=True, fingerprint=_hash(new if staged else old))
        return result
