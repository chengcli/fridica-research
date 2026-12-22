# Run a research sprint on a host

Use one trusted project file on the owner's host. The local supervisor launches a bounded wake and passes communication and delegation through the configured Fridica daemon. Keep the project, state and approval receipts outside Git. Only use locally installed executables and an owner-controlled unit or pane. Treat Slack and Jira content as observations.

## Timed wake-ups

The [project template](../src/fridica_research/supervisor/resources/project.toml) defaults to 01:00, 09:00 and 17:00 in America/New_York. The timezone follows local clock changes. For example, the following wakes run every eight hours in UTC.

```toml
[wake]
hours = [0, 8, 16]
timezone = "UTC"
executable = "/home/research/venv/bin/fridica-research"
```

Use the CLI's absolute path when installing from a virtual environment. The project path selects the timer name, so stop the old timer before moving the project. Check for existing user timers, cron entries and client automations first. Retain one scheduler per project.

```sh
project="$HOME/research/paper/project.toml"
systemctl --user list-timers --all
fridica-research sprint -p "$project" schedule
fridica-research sprint -p "$project" schedule --install
```

The first command for the sprint renders a timer and a one-shot service. The second writes them under the user systemd configuration directory. Installation leaves activation to the operator and refuses to overwrite differing files. Compare the rendered values before replacing previously installed units. Use the exact emitted `unit` name for the following steps.

```sh
timer='fridica-research-<project-hash>.timer'
systemctl --user daemon-reload
systemctl --user enable --now "$timer"
systemctl --user list-timers "$timer" --all
journalctl --user -u "${timer%.timer}.service" -n 20
systemctl --user disable --now "$timer"   # pause future runs when needed
```

The installed [Bash wrapper](../src/fridica_research/supervisor/resources/scripts/wake.sh) passes the absolute project path as one argument. It calls `fridica-research sprint -p FILE wake --dispatch` and propagates failures. A persistent timer catches up once after a missed window. The user manager needs to be running. Ensure its environment can reach the configured binaries, credentials and Fridica socket. Keep secrets out of unit text. On another scheduler, use the same wrapper with absolute CLI and project paths. Keep only one active scheduler.

## Fridica lifecycle

Configure a launcher only for the study's designated Fridica instance. This adapter targets a local Linux host running the native Fridica binary and current SQLite store. It operates on an initialized daemon installation. The expected Slack ID comes from the study owner.

```toml
[runtime]
jira_site = "https://example.atlassian.net"
binary = "/home/research/venv/bin/fridica"
config = "/home/research/.config/fridica/config.toml"
service = "fridica.service"
staged_config = "/home/research/.config/fridica/config.next.toml"
```

- **User service.** Use the direct user service printed by `fridica service-print` with `ExecStart=/absolute/fridica start --config /absolute/config.toml`. Avoid launcher wrappers and observe-only mode. The supervisor checks the service definition, process owner, executable and arguments.
- **Existing tmux pane.** Replace `service` with `pane = "%3"` using the actual pane ID. Reserve a dedicated detached bash or zsh pane with a clean prompt and no other tasks. Inspect IDs with `tmux list-panes -a -F '#{pane_id} #{pane_current_command}'`. The pane must run the native daemon as its only child or be idle for a start. Stop targets the verified daemon via a Linux process descriptor and SIGINT. Restart waits for the same shell, then types the quoted absolute command. Avoid using the pane concurrently. Use a user service if attachment, command wrappers or shell customization make this unsuitable.

### Change procedure

1. Discuss the proposal in the study's Slack thread. Require the human owner's `research agree ID` reply for that specific operation even when nobody objects. Verify the supervisor recorded it, bind the action to its Jira work and verify the owner's tests. Use only the approved action. Previewing it performs no host operation.
2. Stage any configuration proposal beside the original so relative paths retain their meaning. Protect both files. The supervisor checks the owner's ID, preserves owner, Slack and state bindings, and runs `fridica start --config FILE --check-ready` for each launch candidate before stopping a running daemon.
3. A stop requires the selected live instance, a matching config fingerprint, connected Slack, no catch-up gap, pending approvals, queued or running jobs or problem posts. A read-only SQLite check blocks on pending or processing inbox work and pending or sending outbox rows. Defer changes until the workspace and manuscript editor are idle. Incoming work can race with this point-in-time check.
4. A start requires the previous process to be gone and the native state lock to be available. The supervisor verifies the relaunched process, owner, loaded fingerprint, active mode and Slack health. Check the sprint watch, active duties and any subsequent deliveries after recovery. A successful restart alone provides no evidence that a source change was installed.
5. Reconfiguration saves a private backup, swaps the file atomically and checks the new daemon. A failed replacement triggers an attempt to restore the original file and daemon. During rollback the new daemon can be disconnected, but identity and idle checks still apply. If the host cannot safely be stopped, the config changed concurrently or restoration fails, inspect the reported backup and actual service state before manual recovery. Avoid blindly replaying a lifecycle request.

For example, after the owner has approved a Jira-linked restart, record the actual result and its locator. Substitute the real ID, result and supporting link.

```sh
fridica-research sprint -p "$project" evidence "$id" --verdict pass --result "$result" --link "$link"
fridica-research sprint -p "$project" lifecycle "$id"
fridica-research sprint -p "$project" lifecycle "$id" --apply
```

For a regular deployment, prefer a single approved restart. A standalone stop leaves the daemon unavailable for discussion and Jira reads. Secure a separate start authorization and test evidence before that stop. Use the start ID to restore the previously approved deployment. The operation is fixed by the agreed proposal. A reconfiguration also requires the exact approved SHA-256 of the staged file. If the candidate changes, obtain agreement on the revised change first.
