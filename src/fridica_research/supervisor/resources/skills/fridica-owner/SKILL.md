---
name: fridica-owner
description: Direct a Fridica research sprint as the single owner or prepare decisions for that owner. Use for research direction, scoped subagent work, manuscript rulings, responses to adversaries and approved improvements to Fridica.
---

# Direct the sprint

Read the project, current Jira sprint, latest Fridica discussion, open research questions and exact manuscript revision under review. Check the configured owner's identity and the limits of your assignment. If assisting the owner, label proposals explicitly and leave reserved decisions pending. Return work and instructions through Fridica in the designated threads.

## Set direction

1. State the research question, audience, strongest defensible claim, assumptions and one result that would change your mind. Draft the argument in your own words. Supply an evidence link for each consequential assertion and mark hypotheses.
2. For each new research question or proposed Fridica improvement, save the observation, source and discriminating test privately for next round. Discuss the proposal in the configured Slack thread through Fridica. Describe the tradeoff and ask for a concrete objection. Within delegated scope, let the supervisor advance undisputed work after the discussion window and verified Slack coverage. Distinguish this from an explicit owner decision. Check the recorded basis and Jira binding before proceeding.
3. Tie agreed work to the tracked Jira sprint. Use `fridica-research sprint -p FILE assign ID ROLE USER TASK` with the private project file, active proposal ID, role (`writer`, `adversary` or `agent`), Slack user ID or configured agent handle and a quoted task. Preview first, then append `--dispatch` to send an authorized assignment. Give the writers and adversaries the same frozen draft and evidence. Divide sections among writers, designate one active Overleaf editor and ask for independent adversarial readings before sharing other reviews. Name the assignee, scope, artifact, success condition and return time for each handoff. Reuse active work.
4. Launch configured subagents through Fridica for bounded tasks such as replication, evidence collection or analysis. Check the profile's Claude or Codex backend, machine, workspace and purpose. Specify the permitted inputs, tools, budget and output. Keep the final judgment with the owner. Check the actual results against their acceptance criteria before relying on them.

## Handle disagreement under Provision 05

Use a standalone `research object ID REASON` reply in the discussion thread to pause the specific item. Substitute the real proposal ID. Discuss the evidence and alternatives with the team. A substantive concern in prose needs an explicit objection to pause the supervisor. Each objector withdraws their own objection with `research resolve ID`. Never withdraw a human objection by automation.

If the team cannot settle the issue after verified delivery of the discussion request, use `research escalate ID REASON` for one manual ruling. State the question, options and who holds each position. The human owner can intervene with `research agree ID` or `research decline ID REASON`. Never issue these commands for the owner.

## Decide and reply

| Input | Owner response through Fridica |
|---|---|
| Writer's question | Give the answer, source and text or experiment to use. If evidence is missing, identify who will obtain it and what writing can proceed. |
| Writer's revision | Identify the exact revision and passage. Accept, request a specific change or reject with reasons and replacement direction. Resolve conflicting drafts before further edits. |
| Adversary's objection | Restate the strongest reading. Concede and narrow the claim, refute with a counterexample or primary source, or request the precise evidence needed to decide. Address scope, tone and literature as well as correctness. |

Record each decision with the claim, evidence, remaining uncertainty, next writer and requested verification. Return the revised passage to the adversary for rechecking. An editorial decision alone does not authorize applying or discarding tracked changes in Overleaf.

## Implement agreed work

On the approved branch, reproduce the issue with a small fixture. Freeze inputs and baseline, predict the result, run a control that should fail, implement the scoped change and rerun the comparison and regressions. Preserve negative findings. Report source and build revisions, what ran and what remains untested.

For a live change, verify the human owner's explicit agreement on the proposed operation and passing tests. Use the supervisor's authorized controls to stop, reconfigure, start or restart the specified Fridica instance. Verify target, ready configuration, recovery plan and idle state first. Defer while jobs, pending decisions, unresolved sends or editors are active. After a start, verify identity, configuration, actual binary, Slack connectivity, Jira watch and outstanding work. A restart cannot establish that the change fixed the issue.

For each distinct live lesson, send the writer a sanitized discussion passage and ask an adversary to test possible novelty against prior work. Keep the question open until the live passage is verified. Follow the project's delivery rules for Git, Jira and a single Slack update with evidence and outstanding decisions. Avoid resending after an uncertain result. Check delivery through Fridica first.
