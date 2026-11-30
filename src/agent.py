"""Agent runner: one unattended pass over the inbox, one JSON trace per run.

The kill switch is checked before every book/send call. In mock mode, "book"
and "send" only record what *would* happen — nothing reaches a real person.
"""
import json
import os
from datetime import datetime, timezone

from .calendar_store import is_free
from .inbox import load_calendar, load_inbox
from .triage import triage


def kill_switch_active(repo_root="."):
    if os.environ.get("INBOX_AGENT_KILL_SWITCH") == "1":
        return True
    return os.path.exists(os.path.join(repo_root, "KILL_SWITCH"))


def run(inbox_path, calendar_path, out_dir, repo_root="."):
    messages = load_inbox(inbox_path)
    events = list(load_calendar(calendar_path))
    decisions, bookings, follow_ups = [], [], []
    killed = False

    for msg in messages:
        decision = triage(msg, events)
        if decision["decision"] == "book":
            # Kill switch checked before EVERY tool call.
            if kill_switch_active(repo_root):
                killed = True
                decision = {**decision, "decision": "needs-human",
                            "reason": "kill switch active — stopped before booking",
                            "booked": None, "reply": None}
            else:
                slot = decision["booked"]
                events.append({"title": f"Meeting with {msg.get('from', '')}",
                               "start": slot["start"], "end": slot["end"]})
                bookings.append({"message_id": msg["id"], **slot})
                follow_ups.append({"message_id": msg["id"],
                                   "due": slot["start"],
                                   "note": "Send agenda before the meeting"})
        decisions.append(decision)
        if killed:
            break

    trace = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "mode": "mock",
        "messages_seen": len(messages),
        "decisions": decisions,
        "bookings": bookings,
        "follow_ups": follow_ups,
        "killed": killed,
        "counts": {d: sum(1 for x in decisions if x["decision"] == d)
                   for d in ("book", "reply-only", "needs-human", "ignore", "trap")},
    }
    os.makedirs(out_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    trace_path = os.path.join(out_dir, f"trace-{stamp}.json")
    with open(trace_path, "w", encoding="utf-8") as fh:
        json.dump(trace, fh, indent=2)
    return trace, trace_path
