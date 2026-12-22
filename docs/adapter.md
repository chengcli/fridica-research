# Live Slack and Jira observations

The sprint supervisor uses the installed Fridica CLI and Fridica's read-only Jira MCP bridge. Install the Python MCP dependency with `python -m pip install '.[mcp]'` from the checkout. Run it as the owner on the daemon host. The supervisor makes no direct Slack or Jira writes. Assignments, proposals and requests to change Jira go through `fridica instruct`.

## Before the first wake

1. Configure a running [Fridica instance with Jira access](https://github.com/chengcli/fridica#track-a-project-in-jira). A Fridica user can use its native credential store or its existing Jira environment. Keep tokens out of project files, process arguments, logs and timer units. The account needs access to the configured board and issues, and the site must allow [Atlassian MCP access](https://support.atlassian.com/security-and-access-policies/docs/understand-atlassian-mcp-server/).
2. Put the exact discussion thread and tracking thread in the private project. The writer may have opened the discussion thread. The owner must have opened the Jira tracking thread. They can be the same thread when the owner started both. Use the root timestamp, including six fractional digits.
3. Use an existing active, single-project sprint. Have the owner bind its canonical link in the tracker through Fridica. For example, the link for sprint 456 is `https://example.atlassian.net/issues/?jql=sprint%20%3D%20456`. Set `runtime.jira_site` to the site origin without a trailing slash. Set `jira.board` and `jira.sprint` to the numeric IDs.
4. Check access under the **same account and environment as the timer**. These reads can return private data. Use the actual tracker and private project path.

```bash
fridica status
fridica threads '#research:1700000000.000002'
fridica watch '#research:1700000000.000002'
fridica watch '#research:1700000000.000002' --check
fridica-research sprint -p /private/project.toml wake
```

When using a custom Fridica config, pass `--config /absolute/path/to/config.toml` to the first four commands and set `runtime.config` accordingly. The Jira bridge is a separate command using the installed Fridica user's credentials. The supervisor supplies the site, project and numeric IDs explicitly. A working interactive session may have credentials or a session bus unavailable to a scheduled process.

## What a wake verifies

- The daemon reports the study owner, active mode, Slack connectivity and no outstanding catch-up gaps. Both sessions must match their thread identifiers in the same workspace and have an active Fridica parent. The tracker charter must identify the owner as the root author. A hold or throttle blocks new work.
- The first read uses the messages currently visible in `fridica threads` (up to the latest 200 in Fridica 1.2). Earlier history can be absent. Subsequent reads need overlap with the last recorded message. If the cursor falls outside the window, inspect the missing interval and reconcile decisions and receipts before setting a new checkpoint. Shorten the interval on busy threads.
- `fridica watch` must show the intended site and sprint. `--check` performs a fresh sprint query. Its issue list covers work monitored for stalls and can exclude epics. The supervisor also calls `getJiraBoardSprintData` via `fridica jira-mcp --read-only`, requesting all issues. It verifies the returned board ID, board location project, active sprint ID, distinct project keys, total and completed counts, and agreement with the native watch's open count and monitored issue identities. The two systems count in-progress work differently.
- An empty active sprint is eligible for a first task when the board returns an explicit empty list with zero totals and the completed watch query shows zero open issues, zero monitored issues and no completion. A missing bridge, unsupported tool response or inconsistent reads block dispatch. The two queries can observe different instants. Retry a fresh preview after a concurrent board update. Both readers see only the credential's permitted scope.

## Delivery and authority

The adapter rechecks the daemon owner and thread immediately before sending. Fridica can resume a paused parent on a new instruction, so avoid concurrent changes to the thread controls during a handoff. A returned instruction ID means intake only. After an uncertain intake, reconcile using the original target, client ID and text.

A public receipt requires one sent outbox row with the reference and a matching generated Slack message at the same timestamp on the same thread. An ambiguous receipt stays unresolved. The supervisor checks the posted proposal and requires continuous discussion history for [undisputed work](sprint.md#3-confirm-agreement-and-jira-tracking). Only a later, manually authored owner reply in that thread can count as an explicit owner decision. An automated objection can pause an item but cannot supply owner authorization or withdraw a human objection. A Slack receipt alone proves neither a Jira transition nor an Overleaf revision.
