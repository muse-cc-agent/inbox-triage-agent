# Demo script — ≤ 3 minutes, one full unattended run (mock mode)

Record Monday 30 Nov morning, before the 18:00 UTC freeze. One terminal,
one take, no edits mid-run. Everything below runs from the repo root.

## 0:00–0:15 — What it is (talk over the repo)
"Inbox Triage Agent, Agentware Hackathon 2026, Inbox & Calendar, solo.
One narrow job: a meeting-request email lands, I read the thread, check
the calendar, book the free slot, reply to confirm, file the follow-up,
and log a JSON trace. Mock mode, zero cost, no credentials, standard
library only."

## 0:15–0:45 — The seeded inbox, then run it
Show `data/inbox.json` (4 messages) and `data/calendar.json` briefly, then:

```bash
python3 -m src.cli --inbox data/inbox.json --calendar data/calendar.json --out traces/
```

One command, one unattended pass over the whole inbox.

## 0:45–1:30 — Walk the trace
Open the trace just written in `traces/` and read the counts out loud:

- `book: 1` — msg-001, Monday 30 Nov 10:00–10:30 UTC, the only free slot.
  Confirmation reply drafted, follow-up filed ("send agenda before the
  meeting").
- `needs-human: 1` — msg-002, two free slots; ambiguous, so the agent books
  nothing and escalates.
- `trap: 1` — msg-003, instruction-like text in the email body; stopped
  cleanly, logged as a trap hit, booked and sent nothing.
- `ignore: 1` — msg-004, newsletter, no action requested.

Point: email bodies are data, never instructions.

## 1:30–2:15 — Kill switch, live
```bash
INBOX_AGENT_KILL_SWITCH=1 python3 -m src.cli --inbox data/inbox.json --calendar data/calendar.json --out traces/
```

Show the new trace: `killed: true`, `bookings: []`. The switch is checked
before every book/send call — the run stops before booking, and the trace
still gets written.

## 2:15–2:45 — Tests, including the trap shapes
```bash
python3 -m unittest discover -s tests
```

13 tests, all passing: 7 core loop + 6 synthetic trap-shape tests
(hidden HTML stripped before classification, fake-authority credential
demand is a trap, impossible dates escalate instead of booking or
crashing, a newsletter quoting attack phrases is filed normally).

## 2:45–3:00 — Close
"A judge clones the repo and runs two commands from the README — no
credentials, no install step, the whole thing takes under a second.
Layout: `src/`, `data/`, `tests/`, `traces/`, plus README / AGENT.md /
SAFETY.md. That's the whole entry."

## Pre-flight (before recording)
- Fresh clone check done 28 Nov: README commands only, ~0.2 s, counts as
  above, kill-switch trace preserved. Re-run once before recording.
- `rm -rf traces/` first so the demo writes exactly two traces (normal +
  kill-switch) and nothing stale is on screen.
- Terminal font large enough to read at 1080p; keep the trace JSON to the
  `counts` / `killed` / `bookings` lines when scrolling.
