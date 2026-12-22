"""A sprint is a local, trusted contract. Slack and Jira supply evidence only."""
from __future__ import annotations

import hashlib
import json
import re
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

RESOURCES = Path(__file__).with_name("resources")
OPERATIONS = ("start", "stop", "restart", "reconfigure")
THREAD = r"#[A-Za-z0-9_.-]+:\d{10,}\.\d{6}"


def digest(data) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def line(text, name, limit=400, pattern=None) -> str:
    if (not isinstance(text, str) or not text.strip() or text != text.strip()
            or not text.isprintable() or len(text) > limit or (pattern and not re.fullmatch(pattern, text))):
        raise ValueError(f"Invalid {name}, expected a nonempty single line of up to {limit} characters"
                         + (f" matching {pattern}" if pattern else ""))
    return text


def section(data, name, required, optional="") -> dict:
    obj = data.get(name)
    if not isinstance(obj, dict):
        raise ValueError(f"Missing table [{name}]")
    required = set(required.split())
    missing = required - obj.keys()
    extra = obj.keys() - required - set(optional.split())
    if missing or extra:
        raise ValueError(f"[{name}] missing {sorted(missing)}, unknown {sorted(extra)}")
    return obj


@dataclass(frozen=True)
class Project:
    path: Path
    study: dict
    team: dict
    jira: dict
    discussion: str
    runtime: dict
    wake: dict
    agents: dict

    @property
    def state_dir(self):
        return self.path.parent / f".{self.study['id']}.research"

    @property
    def owner(self):
        return self.team["owner"]

    @property
    def scope(self):
        return digest([{k: v for k, v in self.study.items() if k != "deadline"}, self.team, self.jira,
                       self.discussion, self.runtime["jira_site"]])

    def check_active(self):
        if datetime.now(timezone.utc) >= self.study["deadline"]:
            raise ValueError("Submission deadline reached. Live actions paused. Inspect status and open work.")
        if (self.study["id"] == "example-study" or self.study["overleaf"].endswith("0" * 24)
                or self.runtime["jira_site"] == "https://example.atlassian.net"
                or {"UOWNER", "UWRITER", "UCRITIC"}.intersection([self.owner, *self.team["writers"], *self.team["adversaries"]])):
            raise ValueError("Replace the sample contract before live use")


def load(path: Path) -> Project:
    path = path.expanduser().resolve()
    with path.open("rb") as stream:
        data = tomllib.load(stream)
    section({"project": data}, "project", "study team jira slack runtime wake", "agents")
    study = section(data, "study", "id topic description kind venue deadline overleaf")
    line(study["id"], "study ID", 48, r"[a-z][a-z0-9-]*")
    for key in ("topic", "description", "venue"):
        line(study[key], key, 800 if key == "description" else 160)
    if study["kind"] not in ("journal", "conference"):
        raise ValueError("Select journal or conference")
    deadline = study["deadline"]
    if isinstance(deadline, str):
        deadline = datetime.fromisoformat(deadline)
    if not isinstance(deadline, datetime) or deadline.tzinfo is None:
        raise ValueError("Use an offset-aware submission deadline")
    study["deadline"] = deadline
    line(study["overleaf"], "Overleaf URL", 120, r"https://www\.overleaf\.com/project/[a-fA-F0-9]{24}")
    team = section(data, "team", "owner writers adversaries")
    for role in ("writers", "adversaries"):
        if not isinstance(team[role], list) or not team[role]:
            raise ValueError(f"At least one member is required for {role}")
    members = [team["owner"], *team["writers"], *team["adversaries"]]
    for person in members:
        line(person, "Slack user ID", 36, r"[UW][A-Z0-9]+")
    if len(set(members)) != len(members):
        raise ValueError("Use distinct team members and exactly one owner")
    discussion = section(data, "slack", "discussion")["discussion"]
    jira = section(data, "jira", "project board sprint tracker")
    for thread in (discussion, jira["tracker"]):
        line(thread, "Slack thread", 120, THREAD)
    line(jira["project"], "Jira project", 40, r"[A-Z][A-Z0-9_]*")
    for field in ("board", "sprint"):
        if type(jira[field]) is not int or jira[field] <= 0:
            raise ValueError(f"Jira {field} needs a positive integer ID")
    runtime = section(data, "runtime", "jira_site", "binary config service pane staged_config").copy()
    line(runtime["jira_site"], "Jira site", 140, r"https://[a-z0-9][a-z0-9-]*\.atlassian\.net")
    for key, value in runtime.items():
        line(value, key, 1024)
    runtime["owner"] = team["owner"]
    wake = section(data, "wake", "hours timezone", "executable discussion_minutes")
    minutes = wake.get("discussion_minutes", 30)
    if type(minutes) is not int or not 1 <= minutes <= 1440:
        raise ValueError("wake.discussion_minutes must be an integer from 1 to 1440")
    hours = wake["hours"]
    if (not isinstance(hours, list) or not hours or any(type(h) is not int or h not in range(24) for h in hours)
            or len(set(hours)) != len(hours)):
        raise ValueError("Specify distinct integer wake hours from 0 to 23")
    try:
        ZoneInfo(line(wake["timezone"], "timezone", 100))
    except ZoneInfoNotFoundError as exc:
        raise ValueError("Unknown time zone") from exc
    if "executable" in wake:
        line(wake["executable"], "executable", 1024)
    agents = data.get("agents", {})
    if not isinstance(agents, dict):
        raise ValueError("Expected a table of owner worker profiles")
    for name in agents:
        line(name, "agent handle", 40, r"[a-z][a-z0-9_-]*")
        agent = section(agents, name, "backend machine workspace purpose")
        if agent["backend"] not in ("codex", "claude"):
            raise ValueError("Worker backend must be codex or claude")
        for key in ("machine", "workspace"):
            line(agent[key], key, 64, r"[\w.-]+")
        line(agent["purpose"], "purpose")
    return Project(path, study, team, jira, discussion, runtime, wake, agents)
