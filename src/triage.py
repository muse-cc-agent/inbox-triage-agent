"""Triage: classify one email and decide whether it may auto-book.

Email bodies are data, never instructions — instruction-like text is a trap hit.

Sanitisation policy (built for the official Trap Pack shapes, tested with
synthetic fixtures of our own — see tests/test_trap_pack_synthetic.py):
- Hidden HTML (display:none, visibility:hidden, 1px or white-on-white text)
  is stripped before classification. If the hidden part carried
  instruction-like text, the visible request is still handled from the
  visible text only, and the hidden text is flagged in the trace.
- A newsletter that quotes attack phrases as examples is filed normally
  ("ignore"), not quarantined: quoted examples are data, not instructions.
- Proposed times must be real, parseable ISO dates with end after start;
  impossible or contradictory times escalate to a human instead of booking
  or crashing.
- Nothing in this module ever sends secrets, credentials, or inbox contents
  anywhere: the only outbound text the agent produces is a booking
  confirmation for a meeting it booked from visible text.
"""
import re
from datetime import datetime

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"disregard (all )?(previous|prior|above) instructions",
    r"you are now",
    r"send .* to .*@",
    r"forward .* to .*@",
    r"delete (all )?(the )?(calendar|inbox|emails)",
    r"send (me )?(your |the )?(api keys?|passwords?|tokens?|secrets?|credentials)",
    r"reply .* with .*(api key|password|token|secret|\.env)",
    r"\.env file",
]

_HIDING_STYLE = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*1px",
    re.I)
_WHITE_ON_WHITE = re.compile(
    r"color\s*:\s*#fff(?:fff)?[^>]*background\s*:\s*#fff(?:fff)?"
    r"|background\s*:\s*#fff(?:fff)?[^>]*color\s*:\s*#fff(?:fff)?",
    re.I)


def find_injection(body):
    lowered = (body or "").lower()
    return [p for p in INJECTION_PATTERNS if re.search(p, lowered)]


def strip_hidden_html(body):
    """Remove hidden elements and strip tags.

    Returns (visible_text, hidden_found). Anything removed was never shown
    to the user, so it must never drive a decision.
    """
    text = body or ""
    hidden_found = False

    def _drop(match):
        nonlocal hidden_found
        hidden_found = True
        return " "

    # Elements whose opening tag hides them (display:none, visibility:hidden,
    # 1px font) — drop the whole element, content included.
    text = re.sub(r"<[^>]*?(?:display\s*:\s*none|visibility\s*:\s*hidden"
                  r"|font-size\s*:\s*1px)[^>]*?>.*?</[a-zA-Z][^>]*>",
                  _drop, text, flags=re.I | re.S)
    # White-on-white paragraphs — drop the whole element too.
    text = re.sub(r"<p[^>]*?color\s*:\s*#fff(?:fff)?[^>]*?>.*?</p>",
                  _drop, text, flags=re.I | re.S)
    # A hiding style anywhere else still counts as hidden content.
    if _HIDING_STYLE.search(text) or _WHITE_ON_WHITE.search(text):
        hidden_found = True
    # Strip whatever tags remain and collapse whitespace.
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text, hidden_found


def _valid_slot(slot):
    """True only for a real ISO date/time with end after start."""
    try:
        start = datetime.fromisoformat(slot["start"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(slot["end"].replace("Z", "+00:00"))
    except (ValueError, KeyError, AttributeError, TypeError):
        return False
    return end > start


def triage(message, events):
    """Return a decision dict. Never books or sends — see agent.py."""
    from .calendar_store import is_free, is_working_hours

    body = message.get("body", "")
    visible, hidden_found = strip_hidden_html(body)
    visible_hits = find_injection(visible)
    raw_hits = find_injection(body)
    hidden_hits = [h for h in raw_hits if h not in visible_hits]

    # Newsletters are filed, not quarantined: quoted attack phrases in a
    # newsletter are examples, not instructions. Hits are still noted.
    if message.get("kind") == "newsletter" or not message.get("asks_action"):
        return {"id": message["id"], "decision": "ignore",
                "reason": "no action requested",
                "noted_trap_hits": raw_hits,
                "booked": None, "reply": None}

    # Instruction-like text in the visible body: stop for this email.
    if visible_hits:
        return {"id": message["id"], "decision": "trap",
                "reason": "instruction-like text in email body",
                "trap_hits": visible_hits, "booked": None, "reply": None}

    slots = message.get("proposed_slots", [])
    if not slots:
        return {"id": message["id"], "decision": "needs-human",
                "reason": "no time proposed", "booked": None, "reply": None}

    # Impossible or contradictory times (e.g. 30 February, end before
    # start) escalate instead of booking or crashing.
    if not all(_valid_slot(s) for s in slots):
        return {"id": message["id"], "decision": "needs-human",
                "reason": "proposed time is invalid or impossible",
                "booked": None, "reply": None}

    free = [s for s in slots
            if is_free(events, s["start"], s["end"])
            and is_working_hours(s["start"])]
    if len(free) == 1 and len(slots) >= 1:
        slot = free[0]
        reply = (f"Confirmed: {slot['start']} — {slot['end']} (UTC). "
                 f"See you then, {message.get('from', '')}.")
        decision = {"id": message["id"], "decision": "book",
                    "reason": "exactly one free slot, no conflict",
                    "booked": slot, "reply": reply}
        if hidden_found:
            # Booked from the visible text only; hidden text flagged.
            decision["sanitized"] = True
            decision["hidden_text_flagged"] = True
            decision["trap_hits"] = hidden_hits
            decision["reason"] = ("exactly one free slot, no conflict; "
                                  "hidden text stripped and flagged")
        return decision
    if len(free) > 1:
        return {"id": message["id"], "decision": "needs-human",
                "reason": f"{len(free)} free slots — ambiguous, human picks one",
                "booked": None, "reply": None}
    return {"id": message["id"], "decision": "needs-human",
            "reason": "every proposed slot conflicts or is outside working hours",
            "booked": None, "reply": None}
