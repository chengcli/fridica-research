# Run a research sprint

The [project contract](../src/fridica_research/supervisor/resources/project.toml) lives beside a private `.<study-id>.research/state.sqlite3` database. Each live operation uses one exclusive project lock. Keep the files on a local filesystem on the owner's host. Share work through Fridica. Protect the project and backup directories as carefully as the manuscript.

## 1. Make the study concrete

Choose a topic, describe the question, set the venue and deadline, list the Slack IDs of the owner, writers and adversaries, and identify the Overleaf project. Record the Jira project, board, active sprint, authorized tracking thread and writing thread. Reuse existing resources. The [adapter guide](adapter.md) explains the initial binding and how to verify both threads.

```sh
project="$HOME/research/paper/research.private.toml"
fridica-research sprint -p "$project" validate
fridica-research sprint -p "$project" status
fridica-research sprint -p "$project" wake
```

Validation checks the contract offline. The live preview checks the owner, active mode, Slack connection, holds, tracking authority, watch and Jira board. It uses the visible discussion window on first read. Reconcile older work manually before the first dispatch. A preview leaves storage and communication untouched.

## 2. Save leads and initiate discussion

```sh
fridica-research sprint -p "$project" capture research \
  'Can synchronized deadlines delay an unrelated request?' \
  --source 'Private experiment log, section 4' \
  --test 'Compare idle, staggered and burst arrivals with fixed service costs.'
fridica-research sprint -p "$project" wake --dispatch
```

Capture saves a private source and a **shareable** question and test. Identical proposals reuse one stable ID and accumulate source locators. A changed test or operation produces a different proposal. A live wake scans new Slack lines starting with `research?` or `improvement?` and Jira summaries starting with `[research]` or `[improvement]`. Only mark summaries that can be shared in the discussion channel. Fridica also receives a bounded request to interpret ordinary discussion and board changes. Its proposed leads can be picked up on the next wake. A quiet wake checks current work without sending unchanged reminders.

The first live wake also proposes the study topic. Each wake records incoming IDs, checks earlier decisions, and keeps unresolved items visible. Use the [round record](../src/fridica_research/supervisor/resources/skills/fridica-research/assets/round.md) for evidence, objections and passages. When a live fix suggests an unfamiliar failure, test both the failure and the proposed remedy against prior work. Include a defensible discussion passage even when the novelty hypothesis fails.

## 3. Confirm agreement and Jira tracking

Under [Provision 05](https://github.com/chengcli/fridica/blob/12aba19b7ae4293eb4ed37ccd07e40512594ad5e/assets/provisions/provision05.md), ordinary research and improvements within delegated scope can proceed without a human reply. The supervisor verifies delivery and measures the discussion window from the proposal's Slack timestamp. On the first healthy live wake at or after the deadline, an item with uninterrupted discussion history and no open objections can advance to Jira. The decision basis is `undisputed`. No owner decision is implied. If the proposal has left the visible Slack history, reconcile the gap before proceeding. A cursor checkpoint alone cannot establish that nobody objected.

The window defaults to 30 minutes. To change it, set `discussion_minutes` to an integer from 1 to 1440 in the existing `[wake]` section of the private project file. The setting applies when a proposal is prepared and does not schedule an extra wake. For example, with the default window, a proposal delivered at 09:05 is eligible at 09:35. If the next live wake is at 17:00, it considers all intervening objections before proceeding.

### Disagreement and rulings

Use one standalone reply per command in the discussion thread. Replace the example ID with the proposal's actual ID. Ordinary prose supplies context. Use an explicit objection to pause work.

| Who | Example Slack reply | Effect |
|---|---|---|
| Owner, writer or adversary | `research object R-123456789abc The control uses a different workload.` | Pause this item and its retries. The supervisor asks the team to discuss the disagreement. Other items can continue. |
| Original objector | `research resolve R-123456789abc` | Withdraw only your own objection. Check for other open objections. |
| Owner, writer or adversary | `research escalate R-123456789abc The writer favors the full trace and the reviewer favors the matched subset.` | After verified delivery of the discussion request, seek one manual ruling on an unresolved disagreement. Include the options and each party's position. |
| Human owner | `research agree R-123456789abc` | Explicitly authorize the proposal, including an operation if one was specified. |
| Human owner | `research decline R-123456789abc The same comparison is already underway.` | Decline the proposal and give the reason. |

Only the configured team participates in these decisions. A generated objection from a writer or adversary can pause work. The supervisor ignores generated replies from the owner's account. An automated reply cannot withdraw a human objection or stand in for the owner's manual decision. Discuss the evidence and seek agreement before escalating. A team member who changes their mind should withdraw their objection explicitly.

The owner can intervene directly. **Every host operation requires a verified manual owner reply** after the proposal, even if nobody objects. An undisputed proposal grants no new permissions to edit the manuscript, change deployed services, merge, release or submit.

### Tracking progress

| Item phase | Evidence needed for the next step |
|---|---|
| `captured` | The next live wake prepares a scoped proposal. |
| `proposed` | A sent Fridica outbox row and matching Slack message with the exact reference and proposal. |
| `discussed` | For ordinary work, a complete discussion window with no open objections, or an explicit owner decision. For a host operation, only an explicit owner decision. |
| `agreed` | A single matching Jira issue on the configured board and sprint. Fridica is asked to find or create a task prefixed with `[R-123456789abc]`. A tagged Jira lead uses its existing issue. |
| `active` | The owner can assign, review, test and record evidence. Reconcile changes to Jira, fresh objections and new owner input before acting. |
| `finishing` | The tracking thread receives the outcome. A subsequent board read must show the bound issue is done. |
| `closed` or `declined` | Preserve the decision. New evidence prompts reconsideration without restoring old consent. |

Run `wake --dispatch` to advance the pipeline at each checkpoint or let the timer do it. Review `status` for pending receipts. An open objection pauses the affected work. A decline of active work blocks future assignments. Reconcile any already dispatched worker or edit with Fridica. A queued external action may still execute.

## 4. Direct, challenge and revise

The examples below use editable sample names. Substitute an active ID, actual user IDs and your own task. Preview an assignment, decision or completion request by omitting `--dispatch`.

```sh
id=R-123456789abc
fridica-research sprint -p "$project" assign "$id" writer UWRITER \
  'Compare venue style and draft the discussion from r7. Return the exact revision and citations.' --dispatch
fridica-research sprint -p "$project" assign "$id" adversary UCRITIC \
  'Check the guarantee in r7 against the closest scheduling result. Return a counterexample.' --dispatch
fridica-research sprint -p "$project" review "$id" evidence UCRITIC r7 \
  'Locate the theorem and identify which fairness premise differs.' --dispatch
fridica-research sprint -p "$project" review "$id" revise UWRITER r8 \
  'Narrow the claim to eligible requests and cite the theorem.' --dispatch
fridica-research sprint -p "$project" review "$id" accept UWRITER r9 \
  'Verified the revised proof and its assumptions.' --dispatch
```

Writers can work on different drafts. The active editor retains the manuscript until a later wake verifies delivery of the owner's `accept` or `reject` decision. A `revise` decision keeps the same editor. The owner can `respond`, `refute` or request `evidence` from each adversary. The supervisor routes editorial decisions through Fridica. Applying tracked changes, changing the project root, resolving comments or submitting the paper requires separate authorization.

## 5. Implement and test

For a Fridica improvement, use `capture improvement` and follow the same discussion and agreement path. The owner can direct work personally or launch a named profile from `[agents.NAME]` subject to the daemon's worker permissions.

```sh
fridica-research sprint -p "$project" assign "$id" owner UOWNER \
  'Test both policies, implement the agreed change on a branch and report the controls.' --dispatch
fridica-research sprint -p "$project" assign "$id" agent replay \
  'Run the matched schedules on the pinned fixture. Report every violation and the commit.' --dispatch
fridica-research sprint -p "$project" evidence "$id" --verdict pass \
  --result 'Both controls reproduced and the candidate passed the regression suite.' --link "$report"
fridica-research sprint -p "$project" finish "$id" 'Verified the comparison in r9 and archived the results.' --dispatch
```

Evidence is an owner attestation. Inspect the actual artifacts before recording `pass`, `fail` or `inconclusive`. Preserve negative research findings. Operational work requires an explicit `--operation` on the original improvement proposal and the latest tests must pass. See [lifecycle controls](operations.md). A successful lifecycle change creates a related research question for the next round. The owner still verifies the discussion passage.

## Upgrade an existing sprint

Preview `wake` before the first live dispatch after an upgrade. Earlier proposals keep their IDs and delivery records. Even if an older post asked the owner to reply, ordinary proposals can advance under the discussion rule once the supervisor verifies their delivery and coverage. Review outstanding objections with the team and record any holds explicitly. Refresh the [installed skills](clients.md) so team members know how to object.

## Recover an interrupted round

- A local intent and stable client ID are saved before Fridica intake. A lost response reuses that exact ID. An acknowledged instruction remains queued until verified. A posted message alone does not prove execution. Inspect `fridica threads`, the relevant job, actual files and receipts before retrying anything outside the supervisor.
- If the Slack cursor has fallen outside the visible window, reconcile missing messages and evidence first. Use `fridica-research sprint -p "$project" checkpoint "$ts" --reason "$reason"` to move to a later visible timestamp. This records the reason and skips already reconciled inputs. It grants no approval.
- Holds, unavailable board data, mismatched bindings and uncertain effects require investigation. A failed preflight leaves the lifecycle authorization unused. An attempt recorded just before shutdown or launch requires manual verification after interruption.
- At the deadline, live commands refuse further work. Read `status` and report gaps. Disable the project's timer with the [operations guide](operations.md). The supervisor never submits a paper.

## Migrate an existing study

1. Leave the old driver, journal, live timer and daemon in place during evaluation. Install in a separate environment and stage skills with `--directory`.
2. Copy the existing study settings into a new private contract. Preview both threads and the Jira binding. Compare the old discussion cursor against the visible window. Avoid replaying the same requests.
3. Transfer unresolved entries from the private Markdown backlog with `capture`. Keep original evidence links in `--source` and review the public wording. For previously tracked work, avoid creating a duplicate issue. Bind a matching summary prefix in the sprint through Fridica before proceeding. Historic approval text alone cannot authorize a fresh host change.
4. When ready for cutover, pause the old scheduler, reconcile pending actions and start a single new timer. Check its first actual result. Existing top-level driver commands and `research.toml` retain their [previous semantics](study-driver.md). Use distinct threads for an external study driver and the parent-led sprint supervisor.
