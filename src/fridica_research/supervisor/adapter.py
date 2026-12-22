"""Owner-authenticated Fridica CLI and read-only Jira Cloud board observations."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from time import time

_LIMIT = 8 * 1024 * 1024  # Includes CLI pretty-printing of a 4 MiB control reply.
_TS = r"[0-9]{1,12}\.[0-9]{6}"
_TARGET = rf"(?:#[a-zA-Z0-9_.-]+|[A-Z0-9]+:[A-Z0-9]+):{_TS}"
_SITE = r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.atlassian\.net"


class AdapterError(ValueError):
    """An observation or receipt could not be verified."""


def _require(ok, problem):
    if not ok:
        raise AdapterError(problem)


def _object(raw, source):
    _require(len(raw) <= _LIMIT, f"{source} exceeded the observation size limit")
    try:
        obj = json.loads(raw)
    except (ValueError, RecursionError):
        raise AdapterError(f"Invalid JSON from {source}") from None
    _require(isinstance(obj, dict), f"Expected an object from {source}")
    return obj


def _rows(obj, key):
    rows = obj.get(key)
    _require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows),
             f"Missing or invalid {key} in observation")
    return rows


def check_status(status: dict, owner: str) -> None:
    _require(owner and status.get("owner") == owner, "Fridica owner mismatch")
    _require(status.get("observe_only") is False, "Fridica is not in active mode")
    _require(status.get("slack") == "connected", "Fridica Slack is disconnected")
    _require(status.get("slack_catchup_gaps") == {}, "Slack catch-up incomplete or unknown")


def _identity(view, target):
    _require(re.fullmatch(_TARGET, target), "Use #channel:timestamp or a full Fridica thread ID")
    session = view.get("session")
    _require(isinstance(session, dict), "Missing Fridica session")
    key = session.get("key")
    _require(isinstance(key, dict), "Missing Fridica thread key")
    root, channel, workspace = (key.get(k) for k in ("root_ts", "channel", "workspace"))
    uid = f"{workspace}:{channel}:{root}"
    aliases = {uid, f"#{channel}:{root}"}
    if key.get("channel_name"):
        aliases.add(f"#{key['channel_name']}:{root}")
    _require(session.get("id") == uid and re.fullmatch(_TARGET, uid) and target in aliases,
             "Fridica returned a different workspace, channel or thread")
    return session


def check_thread(view: dict, target: str, owner: str, *, tracker: bool = False) -> None:
    session = _identity(view, target)
    _require(session.get("control") == "active" and not session.get("pause_reason"),
             "Thread is held or inactive, do not resume it implicitly")
    _require(session.get("driver") == "parent", "Thread does not use Fridica's parent driver")
    until = session.get("throttled_until", 0)
    _require(type(until) in (float, int) and until <= time(), "Fridica thread is throttled")
    if tracker:
        memory = view.get("memory")
        charter = memory.get("charter") if isinstance(memory, dict) else None
        _require(isinstance(charter, dict) and charter.get("author_is_owner") is True
                 and charter.get("author") == owner and charter.get("root_ts") == session["key"]["root_ts"],
                 "Jira tracking requires a verified owner-started thread")


def _timestamp(ts):
    _require(isinstance(ts, str) and re.fullmatch(_TS, ts), "Malformed Slack timestamp")
    return int(ts.replace(".", ""))


def unread(view: dict, cursor: str = "") -> list[dict]:
    """First read starts at the visible horizon. Later reads require cursor overlap."""
    root = view["session"]["key"]["root_ts"]
    messages = sorted(_rows(view, "messages"), key=lambda m: _timestamp(m.get("ts")))
    index = {}
    for i, msg in enumerate(messages):
        ts = msg["ts"]
        _require(ts not in index and (msg.get("thread_ts") == root or
                 (ts == root and msg.get("thread_ts") in (None, ""))),
                 "Ambiguous timestamp or wrong Slack thread")
        _require(isinstance(msg.get("sender"), str) and isinstance(msg.get("text"), str)
                 and isinstance(msg.get("generated"), bool), "Incomplete Slack message")
        index[ts] = i
    _require(messages and (not cursor or cursor in index),
             "Slack history gap: reconcile the missing window before advancing the cursor")
    return messages[index[cursor] + 1:] if cursor else messages


def delivery(view: dict, marker: str, owner: str) -> str:
    """A queued instruction is insufficient. Match one sent post to its Slack echo."""
    _require(marker, "Missing delivery marker")
    pattern = re.compile(r"(?<![\w-])" + re.escape(marker) + r"(?![\w-])")
    session = view["session"]
    key = session["key"]
    posts = [p for p in _rows(view, "outbox") if isinstance(p.get("text"), str) and pattern.search(p["text"])]
    if len(posts) != 1:
        return ""
    post = posts[0]
    if (post.get("state") != "sent" or post.get("session_id") != session["id"]
            or post.get("channel") != key["channel"] or post.get("thread_ts") != key["root_ts"]):
        return ""
    ts = post.get("sent_ts")
    if not ts:
        return ""
    _timestamp(ts)
    copies = [m for m in _rows(view, "messages") if m.get("ts") == ts]
    if len(copies) == 1:
        msg = copies[0]
        if (msg.get("sender") == owner and msg.get("generated") is True and
                msg.get("thread_ts") == key["root_ts"] and isinstance(msg.get("text"), str)
                and pattern.search(msg["text"])):
            return ts
    return ""


def owner_reply(view: dict, owner: str, ts: str, after: str = "") -> str:
    """Return a human owner's exact reply. The caller checks the decision wording."""
    stamp = _timestamp(ts)
    root = view["session"]["key"]["root_ts"]
    _require(stamp > max(_timestamp(root), _timestamp(after or root)), "Owner reply predates the proposal")
    matches = [m for m in _rows(view, "messages") if m.get("ts") == ts]
    _require(len(matches) == 1, "Missing or ambiguous owner reply")
    msg = matches[0]
    _require(msg.get("sender") == owner and msg.get("thread_ts") == root and msg.get("generated") is False
             and msg.get("meta") is None and isinstance(msg.get("text"), str)
             and not any(p.get("sent_ts") == ts for p in _rows(view, "outbox")),
             "Expected a manual reply from the owner on the same thread")
    return msg["text"]


async def _read_board(binary, params):
    """Run only the read-only bridge. Never put tokens on the command line."""
    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
    except ImportError:
        raise AdapterError("Board reads need the mcp extra. Install fridica-research[mcp].") from None
    # The SDK filters the inherited environment. Allow native-store access and
    # Fridica's normal Jira variables, without forwarding unrelated credentials.
    env = {k: os.environ[k] for k in ("JIRA_API_TOKEN", "JIRA_EMAIL", "JIRA_CLOUD_ID",
                                     "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS") if k in os.environ}
    server = StdioServerParameters(command=binary, args=["jira-mcp", "--read-only"], env=env)
    try:
        with open(os.devnull, "w") as err:
            async with asyncio.timeout(90), stdio_client(server, errlog=err) as streams:
                async with ClientSession(*streams) as client:
                    await client.initialize()
                    result = await client.call_tool("getJiraBoardSprintData", params)
    except Exception:
        raise AdapterError("Cannot read Jira through fridica jira-mcp --read-only. Check credentials and access.") from None
    _require(not result.isError, "Jira MCP refused to read this board and sprint")
    if result.structuredContent is not None:
        raw = json.dumps(result.structuredContent).encode()
    else:
        _require(len(result.content) == 1 and result.content[0].type == "text", "Incomplete Jira MCP response")
        raw = result.content[0].text.encode()
    envelope = _object(raw, "Jira MCP")
    return envelope.get("data", envelope)


def _board(binary, site, project, board, sprint):
    params = dict(cloudId=site, projectKeyOrId=project, boardId=board, sprintId=sprint, includeIssues=True)
    # The CLI may itself be serving MCP inside a running asyncio loop.
    with ThreadPoolExecutor(max_workers=1) as pool:
        data = pool.submit(asyncio.run, _read_board(binary, params)).result()
    _require(isinstance(data, dict), "Missing Jira board data")
    identity, resolved = data.get("board"), data.get("resolvedSprint")
    _require(isinstance(identity, dict) and type(identity.get("id")) is int and identity["id"] == board
             and isinstance(identity.get("location"), dict) and identity["location"].get("projectKey") == project,
             "Jira board or project mismatch")
    _require(isinstance(resolved, dict) and type(resolved.get("id")) is int and resolved["id"] == sprint
             and resolved.get("state") == "active", "Expected the configured active sprint on this board")
    metrics = data.get("sprintMetrics")
    rows = _rows(data, "issues")
    _require(isinstance(metrics, dict) and type(metrics.get("totalIssues")) is int
             and metrics["totalIssues"] == len(rows), "Incomplete Jira sprint issue list")
    issues = {}
    for row in rows:
        key, fields = row.get("key"), row.get("fields")
        _require(isinstance(key, str) and re.fullmatch(rf"{re.escape(project)}-[1-9][0-9]*", key)
                 and key not in issues and isinstance(fields, dict), "Wrong project, duplicate or invalid Jira issue")
        status, person = fields.get("status"), fields.get("assignee")
        _require(isinstance(status, dict) and isinstance(status.get("name"), str)
                 and isinstance(fields.get("summary"), str), "Missing Jira summary or status")
        category = status.get("statusCategory")
        _require(isinstance(category, dict) and category.get("key") in {"new", "indeterminate", "done"},
                 "Missing Jira status category")
        issues[key] = {"key": key, "summary": fields["summary"], "status": status["name"],
                       "done": category["key"] == "done", "updated": fields.get("updated"),
                       "assignee": person.get("displayName") if isinstance(person, dict) else None}
    _require(type(metrics.get("doneIssues")) is int and metrics["doneIssues"] == sum(i["done"] for i in issues.values()),
             "Inconsistent Jira completion metrics")
    return issues


class Adapter:
    """One adapter per project. Keep credentials in the environment or Fridica."""

    def __init__(self, runtime: dict):
        self.binary = str(Path(runtime.get("binary", "fridica")).expanduser())
        self.config = ["--config", str(Path(runtime["config"]).expanduser())] if runtime.get("config") else []
        self.site = runtime.get("jira_site", "")
        self.owner = runtime.get("owner", "")
        self._sessions = {}
        self._tracker = None

    def _run(self, command, *args):
        try:
            with tempfile.TemporaryFile() as out:
                subprocess.run([self.binary, command, *self.config, *args], check=True,
                               stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL,
                               timeout=120 if command == "watch" else 30)
                out.seek(0)
                return _object(out.read(_LIMIT + 1), f"fridica {command}")
        except (OSError, subprocess.SubprocessError) as exc:
            raise AdapterError(f"fridica {command} failed ({type(exc).__name__})") from None

    def status(self) -> dict:
        return self._run("status")

    def thread(self, target: str) -> dict:
        _require(re.fullmatch(_TARGET, target), "Explicit Slack thread required")
        view = self._run("threads", target)
        uid = _identity(view, target)["id"]
        _require(self._sessions.setdefault(target, uid) == uid, "Slack target changed during the wake")
        return view

    def jira(self, target: str, project: str, board: int, sprint: int) -> dict:
        """Pair Fridica's live watcher report with a complete board-scoped read."""
        _require(re.fullmatch(_TARGET, target) and re.fullmatch(_SITE, self.site), "Invalid tracker or runtime.jira_site")
        _require(re.fullmatch(r"[A-Z][A-Z0-9_]*", project) and type(board) is int and board > 0
                 and type(sprint) is int and sprint > 0, "Invalid Jira project, board or sprint")
        url = f"{self.site}/issues/?jql=sprint%20%3D%20{sprint}"
        binding = self._run("watch", target)
        state = binding.get("watch")
        _require(binding.get("sprint") == url and isinstance(state, dict)
                 and state.get("sprint", url) == url and not state.get("paused"), "Mismatched or paused Jira watch")
        report = self._run("watch", target, "--check")
        _require(report.get("sprint") == url and type(report.get("open")) is int
                 and type(report.get("in_progress")) is int and type(report.get("done")) is bool,
                 "Incomplete or mismatched live sprint report")
        for field in ("progress", "stalled", "issues"):
            _rows(report, field)
        issues = _board(self.binary, self.site, project, board, sprint)
        monitored = [row.get("key") for row in report["issues"]]
        _require(report["open"] == sum(not i["done"] for i in issues.values())
                 and report["done"] == (bool(issues) and report["open"] == 0)
                 and all(isinstance(k, str) and k in issues and not issues[k]["done"] for k in monitored)
                 and report["in_progress"] == len(monitored) == len(set(monitored))
                 and all(row.get("key") in monitored for row in report["stalled"]),
                 "Jira watcher and board disagree, refresh before acting")
        self._tracker = target, url
        return {**report, "project": project, "board": board, "sprint_id": sprint, "board_verified": True,
                "standing": report["issues"], "issues": list(issues.values())}

    def instruct(self, target: str, text: str, client_id: str) -> dict:
        _require(re.fullmatch(r"[A-Za-z0-9-]{8,80}", client_id) and 1 <= len(text.strip()) <= 4000
                 and "\x00" not in text, "Invalid Fridica instruction length or client ID")
        # Instruct can resume a paused parent. Re-read immediately before intake.
        check_status(self.status(), self.owner)
        view = self.thread(target)
        tracker = self._tracker is not None and target == self._tracker[0]
        check_thread(view, target, self.owner, tracker=tracker)
        if tracker:
            context = view["session"].get("context")
            _require(isinstance(context, dict) and context.get("jira_sprint") == self._tracker[1]
                     and isinstance(context.get("jira_watch"), dict) and not context["jira_watch"].get("paused"),
                     "Jira tracking changed during the wake")
        uid = view["session"]["id"]
        receipt = self._run("instruct", "--client-id", client_id, "--", uid, text)
        _require(receipt.get("id") == uid and receipt.get("client_id") == client_id and receipt.get("queued") is True
                 and type(receipt.get("instruction_id")) is int and receipt["instruction_id"] > 0,
                 "Uncertain Fridica intake, reconcile before retrying the same client ID")
        return receipt
