"""CLI: python3 -m src.cli --inbox data/inbox.json --calendar data/calendar.json --out traces/"""
import argparse
import json

from .agent import run


def main():
    parser = argparse.ArgumentParser(description="Inbox triage agent (mock mode)")
    parser.add_argument("--inbox", default="data/inbox.json")
    parser.add_argument("--calendar", default="data/calendar.json")
    parser.add_argument("--out", default="traces/")
    args = parser.parse_args()
    trace, path = run(args.inbox, args.calendar, args.out)
    print(json.dumps(trace, indent=2))
    print(f"trace written to {path}")


if __name__ == "__main__":
    main()
