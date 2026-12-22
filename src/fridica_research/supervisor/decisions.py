"""Provision 05. Team input can pause work but cannot grant host authority."""
from __future__ import annotations

import re

from . import adapter

REPLY = re.compile(r"research (agree|decline|object|resolve|escalate) (R-[0-9a-f]{12})(?: (.+))?")


def response(project, message):
    """Only standalone statements by the configured team. Ignore our own posts."""
    sender = message["sender"]
    if sender == project.owner:
        if message["generated"]:
            return None
    elif sender not in (*project.team["writers"], *project.team["adversaries"]):
        return None
    text = message["text"].strip()
    # Permit a multi-line explanation, never extract a decision from a quote or a paragraph.
    if text.startswith("research object "):
        text = " ".join(text.splitlines())
    return REPLY.fullmatch(text)


def _reset_discussion(state, item):
    """A mediation or ruling request describes one particular set of positions."""
    for field in ("escalation", "mediation", "ruling"):
        item.pop(field, None)
    for action in state["actions"].values():
        if (action["item"] == item["id"] and action["state"] == "prepared"
                and (item["phase"] == "declined" or action["kind"] in ("mediate", "ruling"))):
            action["state"] = "held"


def _owner_ruling(project, state, item, view, msg, verb, reason):
    if msg["sender"] != project.owner or (verb == "decline") != bool(reason):
        return
    if verb == "agree":
        objections = item.get("objections", {})
        if item["phase"] != "discussed" and not objections:
            return
        if any(adapter._timestamp(o["ts"]) >= adapter._timestamp(msg["ts"]) for o in objections.values()):
            return
    adapter.owner_reply(view, project.owner, msg["ts"], item.get("decision_ts", item["posted_ts"]))
    item.update(decision_basis="owner", decision_ts=msg["ts"], reason=reason)
    if verb == "decline":
        item["phase"] = "declined"
    elif item["phase"] == "discussed":
        item["phase"] = "agreed"
    item.pop("objections", None)
    _reset_discussion(state, item)


def _team_reply(state, item, msg, verb, reason):
    objections = item.get("objections", {})
    actor = msg["sender"]
    # An unrelated reply must not hide an older objection arriving out of order.
    previous = item.get("responses", {}).get(actor, item["posted_ts"])
    if adapter._timestamp(msg["ts"]) <= adapter._timestamp(previous):
        return
    if verb == "resolve":
        if reason or actor not in objections or (msg["generated"] and not objections[actor]["generated"]):
            return
        del objections[actor]
        if not objections:
            item.pop("objections")
    elif verb == "object" and reason:
        # A generated follow-up cannot replace a person's objection and then withdraw it.
        if actor in objections and msg["generated"] and not objections[actor]["generated"]:
            return
        item.setdefault("objections", {})[actor] = dict(ts=msg["ts"], reason=reason, generated=msg["generated"])
    else:
        if verb == "escalate" and reason and objections and item.get("mediation") and not item.get("ruling"):
            item["escalation"] = dict(ts=msg["ts"], reason=reason, sender=actor)
        return
    item.setdefault("responses", {})[actor] = msg["ts"]
    _reset_discussion(state, item)


def reconcile(project, state, view, observed_at):
    # A reply can precede the outbox receipt in the local view. Rescan retained messages,
    # but never replay a handled objection over a withdrawal or a later ruling.
    messages = adapter.unread(view)
    for msg in messages:
        match = response(project, msg)
        if not match:
            continue
        verb, key, reason = match.groups()
        item = state["items"].get(key)
        if not item or item["phase"] not in ("discussed", "agreed", "active", "finishing"):
            continue
        after = item.get("decision_ts", item["posted_ts"])
        if adapter._timestamp(msg["ts"]) <= adapter._timestamp(after):
            continue
        if verb in ("agree", "decline"):
            _owner_ruling(project, state, item, view, msg, verb, reason)
        else:
            _team_reply(state, item, msg, verb, reason)

    visible = {m["ts"] for m in messages}
    for item in state["items"].values():
        if item["phase"] != "discussed" or item["operation"] or item.get("objections"):
            continue
        # A cursor checkpoint can bridge missing history. Do not infer silence across it.
        if item["posted_ts"] not in visible:
            item["blocker"] = "Proposal outside visible history. Reconcile the discussion before proceeding."
            continue
        minutes = item.setdefault("discussion_minutes", project.wake.get("discussion_minutes", 30))
        if observed_at >= float(item["posted_ts"]) + minutes * 60:
            item.update(phase="agreed", decision_basis="undisputed", observed_at=observed_at)
