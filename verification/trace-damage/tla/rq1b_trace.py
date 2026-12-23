"""Turn the RQ1 pair B event log (SQLite triggers, commit order) into a WatchWake trace.

Usage: python3 rq1b_trace.py RUN.json OUT_TRACE.json
Mapping (documented abstraction):
  obligation inserted open        -> Start, Finish(TRUE)  (the fixture's timer stands in for the poll that opened the ask)
  thread control changed          -> Toggle (epoch is the model's ghost counter of controls)
  due-wake inbox row inserted     -> Sweep
  inbox pending -> processing     -> Claim
  inbox processing -> pending     -> Settle (returned)
  inbox processing -> done/dropped (+ obligation change in the same commit) -> Settle (spent; due handled if active)
  test marker Reopen              -> Restart
"""
import json
import pathlib
import sys

run = json.loads(pathlib.Path(sys.argv[1]).read_text())
st = {"epoch": 0, "paused": False, "poll": 3, "retired": False, "due": "none", "token": "none", "crash": 0}
trace = [dict(st, action="Init")]
def emit(action, **kw):
    st.update(kw); trace.append(dict(st, action=action))
events = run["events"]; i = 0
while i < len(events):
    e = events[i]
    t, old, new = e["tbl"], e["old"], e["new"]
    if t == "obligation" and old is None:
        emit("Start", poll=0); emit("Finish", poll=3, due="open")
    elif t == "thread":
        emit("Toggle", epoch=st["epoch"] + 1, paused=new != "active")
    elif t == "inbox" and e["kind"] == "obligation_due":
        if old is None:
            emit("Sweep", token="queued")
        elif (old, new) == ("pending", "processing"):
            emit("Claim", token="claimed")
        elif (old, new) == ("processing", "pending"):
            emit("Settle", token="queued")
        elif old == "processing":
            due = st["due"]
            # an obligation change in the same commit belongs to this Settle
            for j in (i - 1, i + 1):
                if 0 <= j < len(events) and events[j]["tbl"] == "obligation" and events[j]["old"] is not None:
                    due = "open" if events[j]["new"] in ("open", "deferred") else "handled"
                    if j == i + 1:
                        i += 1
            emit("Settle", token="spent", due=due)
        else:
            raise SystemExit(f"unmapped inbox event {e}")
    elif t == "obligation":
        nxt = events[i + 1] if i + 1 < len(events) else None
        if nxt and nxt["tbl"] == "inbox" and nxt["old"] == "processing":
            pass  # merged into the following Settle
        else:
            raise SystemExit(f"obligation change outside a Settle: {e}")
    elif t == "test" and e["note"] == "Reopen":
        emit("Restart", crash=st["crash"] + 1, poll=3,
             token="queued" if st["token"] == "claimed" else st["token"])
    else:
        raise SystemExit(f"unmapped event {e}")
    i += 1
pathlib.Path(sys.argv[2]).write_text(json.dumps(trace, indent=1))
print(" -> ".join(f'{s["action"]}' for s in trace))
