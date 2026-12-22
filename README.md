# Fridica Research

Fridica Research coordinates a paper and its experiments as a Jira sprint. It runs above [Fridica](https://github.com/chengcli/fridica). A CLI, editable skills and a project-specific MCP server give an AI client the same view of the research agenda. Fridica handles Slack, Jira changes, worker placement and manuscript access.

A study can ask a scientific question, investigate a problem in Fridica itself, or do both. Each discovery gets a durable ID. The team discusses each proposal on Slack. Under [Fridica Provision 05](https://github.com/chengcli/fridica/blob/12aba19b7ae4293eb4ed37ccd07e40512594ad5e/assets/provisions/provision05.md), undisputed work within delegated scope proceeds without a manual ruling.

## Start a study

Use Python 3.11 or newer on the owner's host. Install from this checkout into a private environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install '.[mcp]'
project="$HOME/research/paper/research.private.toml"
fridica-research sprint -p "$project" init
```

Edit the private copy of the [project template](src/fridica_research/supervisor/resources/project.toml). Set the question and description, journal or conference, offset-aware deadline, Overleaf project, unique team members, discussion thread, Jira board and active sprint. Bind the sprint to an owner-started tracking thread through Fridica. The writing thread can have a different starter. See the [connection checks](docs/adapter.md).

```sh
fridica-research sprint -p "$project" validate
fridica-research sprint -p "$project" install --client claude  # or codex
fridica-research sprint -p "$project" wake                     # read-only preview
```

The installer copies four editable skills, preserves local edits and prints an MCP configuration. [Connect a client](docs/clients.md) to enable project tools. The first live wake proposes the study topic, so review its audience and wording first.

```sh
fridica-research sprint -p "$project" wake --dispatch
fridica-research sprint -p "$project" status
fridica-research sprint -p "$project" schedule                 # preview timed wake-ups
```

Use [one scheduler per project](docs/operations.md). The sample timer runs at 01:00, 09:00 and 17:00 Eastern. Installing the package leaves the daemon, timers and existing studies unchanged.

## Who does what

| Role | Responsibility |
|---|---|
| [Owner](src/fridica_research/supervisor/resources/skills/fridica-owner/SKILL.md) · exactly one | Direct the research, draft the argument, accept, reject or return a revision, answer or refute objections, ask for evidence and launch bounded workers. Own implementation, tests and operational changes. |
| [Writer](src/fridica_research/supervisor/resources/skills/fridica-writer/SKILL.md) · one or more | Read published work from the venue, propose the style and structure, integrate the owner's draft, verify evidence and references, and edit Overleaf one writer at a time. |
| [Adversary](src/fridica_research/supervisor/resources/skills/fridica-adversary/SKILL.md) · one or more | Read independently, proofread, challenge logic, scope, tone, evidence and novelty against primary literature, and recheck the revision. |

The team needs at least three distinct people. Configured agents assist the owner and cannot fill a required human role.

## From a finding to a revision

1. **Capture.** Save discoveries immediately, including failed experiments, surprising behavior and new angles from the literature. Each [research round](src/fridica_research/supervisor/resources/skills/fridica-research/SKILL.md) reviews pending IDs across dates and failed runs.
2. **Discuss.** After verified delivery, allow 30 minutes by default for objections. The first healthy live wake at or after that deadline advances undisputed proposals with uninterrupted Slack coverage. Team members can pause an item with `research object ID REASON`. Discuss objections first and escalate only unresolved disagreements.
3. **Track.** Fridica reuses or creates the agreed Jira item. The supervisor reads the issue back in the configured sprint before it enables assignments.
4. **Iterate.** The owner directs writers, adversaries and named Claude or Codex workers through Fridica. Check the actual draft, tests and literature before recording evidence. A distinct operational lesson also needs a verified discussion passage.
5. **Verify.** The owner requests completion with an outcome. A subsequent wake checks the Jira status. Host changes require explicit owner authorization for the specific operation, passing evidence, a local apply and readiness checks.

See the [worked sprint and recovery guide](docs/sprint.md) for discussion settings, Slack commands and limits. The [operations guide](docs/operations.md) covers scheduled Bash wake-ups, systemd, tmux, backups and rollback.

## Coordination experiments

[Hard requirements and soft contracts](docs/hard-soft-requirements.md) asks
what happens when a planner repeatedly defers an outstanding duty.
[The transition method](docs/transition-method.md) separates advisory steps
from decisions that change protected state. [Independent replication](docs/transaction-replication.md)
sets out a test on a second protocol.

The [reproduction guide](verification/coordination/README.md) covers the bounded
TLA+ models, negative controls and replay against a pinned Fridica checkout.
These are source-tree experiments. Running the sprint supervisor requires
neither Java nor Rust.

## Existing users

The [study and wave driver](docs/study-driver.md), [protocol](docs/protocol.md), old `research.toml` format, ledger, GitHub integrations, replay corpora and top-level commands remain available. The sprint supervisor uses a separate project file and SQLite journal. Follow the [migration checklist](docs/sprint.md#migrate-an-existing-study) before switching an active project.

## Development

```sh
python -m pip install -e '.[dev]'
ruff check .
python -m pytest -q
```

The [supervisor](src/fridica_research/supervisor) separates project validation, pure planning, durable orchestration, read-only observations, client interfaces and host operations. The [workflow tests](tests/test_supervisor.py), [adapter tests](tests/test_supervisor_adapter.py) and [lifecycle tests](tests/test_supervisor_operations.py) use synthetic data. Existing integration tests need permission to open local sockets.
