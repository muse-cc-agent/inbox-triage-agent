"""Local calendar store (mock mode). Events are dicts with ISO start/end."""
from datetime import datetime


def _parse(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def is_free(events, start_iso, end_iso):
    """True when the slot overlaps no existing event."""
    start, end = _parse(start_iso), _parse(end_iso)
    for ev in events:
        ev_start, ev_end = _parse(ev["start"]), _parse(ev["end"])
        if start < ev_end and end > ev_start:
            return False
    return True


def is_working_hours(start_iso):
    """Working hours: 09:00-17:00 UTC, Mon-Fri."""
    start = _parse(start_iso)
    return start.weekday() < 5 and 9 <= start.hour < 17
