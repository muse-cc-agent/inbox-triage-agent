"""Seeded inbox loading. Mock mode only — no real mail is read or sent."""
import json


def load_inbox(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data["messages"]


def load_calendar(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data["events"]
