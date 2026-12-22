"""Common CLI surface for AI clients, interactive use and unattended wakes."""
import json
import os
import shutil
import sqlite3
import sys
from pathlib import Path

from . import engine, operations, pipeline
from .project import OPERATIONS, RESOURCES, load


def add_sprint(commands):
    root = commands.add_parser("sprint", help="supervise a Jira research sprint, role reviews and wake-ups")
    root.add_argument("-p", "--project", type=Path, default=Path("research.private.toml"), help="private project TOML")
    sub = root.add_subparsers(dest="operation", required=True)
    sub.add_parser("init", help="write a project template without overwriting an existing file")
    sub.add_parser("validate", help="validate the local contract offline")
    sub.add_parser("status", help="show private opportunities, objections, decisions and Fridica receipts")
    install = sub.add_parser("install", help="copy editable role skills and print project-bound MCP settings")
    install.add_argument("--client", choices=("claude", "codex"), required=True)
    install.add_argument("--directory", type=Path, help="override the client's skills directory")
    install.add_argument("--backup", action="store_true", help="move conflicting skill folders to .bak before updating")
    mcp = sub.add_parser("mcp", help="start the project-bound MCP server on stdio (read-only by default)")
    mcp.add_argument("--allow-capture", action="store_true", help="expose local capture writes")
    mcp.add_argument("--allow-dispatch", action="store_true", help="expose live wake, assignments and owner decisions")
    schedule = sub.add_parser("schedule", help="render user systemd units for the configured hours and timezone")
    schedule.add_argument("--install", action="store_true", help="install units without enabling or starting them")
    wake = sub.add_parser("wake", help="check Slack and Jira, preview the next round")
    checkpoint = sub.add_parser("checkpoint", help="recover from a manually reconciled Slack history gap")
    checkpoint.add_argument("timestamp", help="last reconciled, still visible message timestamp")
    checkpoint.add_argument("--reason", required=True)
    capture = sub.add_parser("capture", help="save a question for the next round, with a private source locator")
    capture.add_argument("kind", choices=("research", "improvement"))
    capture.add_argument("question", help="discussion-safe question")
    capture.add_argument("--source", required=True)
    capture.add_argument("--test", required=True, help="discussion-safe test or comparison")
    capture.add_argument("--operation", dest="change", choices=OPERATIONS, default="")
    assign = sub.add_parser("assign", help="owner direction to a writer, adversary, owner or named worker")
    assign.add_argument("id")
    assign.add_argument("role", choices=pipeline.ROLES)
    assign.add_argument("recipient", help="Slack user ID or configured agent name")
    assign.add_argument("task", help="bounded direction and expected output")
    review = sub.add_parser("review", help="owner decision on a draft or response to criticism")
    review.add_argument("id")
    review.add_argument("decision", choices=pipeline.REVIEWS)
    review.add_argument("recipient")
    review.add_argument("revision")
    review.add_argument("reason")
    evidence = sub.add_parser("evidence", help="record the owner's verified result and private evidence locator")
    evidence.add_argument("id")
    evidence.add_argument("--verdict", required=True, choices=("pass", "fail", "inconclusive"))
    evidence.add_argument("--result", required=True)
    evidence.add_argument("--link", required=True)
    finish = sub.add_parser("finish", help="request Jira completion, verified by a subsequent wake")
    finish.add_argument("id")
    finish.add_argument("outcome", help="shareable outcome and revision")
    lifecycle = sub.add_parser("lifecycle", help="preview or apply the agreed operation once")
    lifecycle.add_argument("id")
    lifecycle.add_argument("--apply", action="store_true")
    for cmd in (wake, assign, review, finish):
        cmd.add_argument("--dispatch", action="store_true", help="persist and send through Fridica")


def install_skills(args):
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex") if args.client == "codex" else Path.home() / ".claude"
    root = (args.directory or home / "skills").expanduser()
    sources = sorted(p for p in (RESOURCES / "skills").iterdir() if (p / "SKILL.md").is_file())
    if len(sources) != 4:
        raise RuntimeError("Missing packaged role skills")
    plan = []
    for src in sources:
        dest = root / src.name
        backup = root.parent / (root.name + "-backups") / (src.name + ".bak")
        if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
            raise ValueError(f"Refusing non-directory or symlink at {dest}")
        if dest.is_dir():
            paths = (p.relative_to(src) for p in src.rglob("*") if p.is_file())
            if all((dest / p).is_file() and (dest / p).read_bytes() == (src / p).read_bytes() for p in paths):
                continue
            if not args.backup or backup.exists() or backup.is_symlink():
                raise ValueError(f"Existing edits in {dest}. Inspect them first and use --backup with a free .bak path.")
        plan.append((src, dest, backup))
    root.mkdir(parents=True, exist_ok=True)
    for src, dest, backup in plan:
        if dest.exists():
            backup.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            dest.rename(backup)
        shutil.copytree(src, dest)
    exe = shutil.which("fridica-research") or str(Path(sys.executable).with_name("fridica-research"))
    return {"skills": [str(root / p.name) for p in sources],
            "mcpServers": {"fridica-research": {"command": exe,
                           "args": ["sprint", "-p", str(args.project.expanduser().resolve()), "mcp"]}}}


def execute(args):
    cmd = args.operation
    if cmd == "install":
        return install_skills(args)
    if cmd == "init":
        path = args.project.expanduser().absolute()
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as out:
            os.fchmod(out.fileno(), 0o600)
            out.write((RESOURCES / "project.toml").read_bytes())
        return {"template": str(path), "next": "Replace all sample values and run validate"}
    project = load(args.project)
    if cmd == "validate":
        try:
            project.check_active()
            live = True
        except ValueError:
            live = False
        return {"valid": True, "eligible_for_live_checks": live, "study": project.study["id"],
                "deadline": project.study["deadline"].isoformat(), "owner": project.owner,
                "team_size": 1 + len(project.team["writers"]) + len(project.team["adversaries"])}
    if cmd == "mcp":
        from .server import build_server
        build_server(project, args.allow_capture, args.allow_dispatch).run(transport="stdio")
        return None
    if cmd == "schedule":
        if args.install:
            project.check_active()
        return operations.schedule(project.path, project.wake, install=args.install)
    if cmd == "status":
        return engine.status(project)
    if cmd == "checkpoint":
        return engine.checkpoint(project, args.timestamp, args.reason)
    if cmd == "capture":
        return engine.capture(project, args.kind, args.question, args.source, args.test, args.change)
    if cmd == "wake":
        result = engine.wake(project, dispatch=args.dispatch)
        if args.dispatch:  # Keep private issue and conversation data out of the systemd journal.
            return {"round": result["round"], **result["last_wake"],
                    "states": {i["id"]: i["phase"] for i in result["items"]},
                    "blocked": [i["id"] for i in result["items"] if i.get("blocker")]}
        return result
    if cmd == "evidence":
        return engine.evidence(project, args.id, args.result, args.link, args.verdict)
    if cmd == "lifecycle":
        return engine.lifecycle(project, args.id, apply=args.apply)
    fields = {"assign": ("role", "recipient", "task"), "review": ("decision", "recipient", "revision", "reason"),
              "finish": ("outcome",)}
    return engine.command(project, args.id, cmd, {k: getattr(args, k) for k in fields[cmd]}, dispatch=args.dispatch)


def run(args):
    try:
        result = execute(args)
        if result is not None:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        print(f"Sprint blocked: {exc}", file=sys.stderr)
        return 1
