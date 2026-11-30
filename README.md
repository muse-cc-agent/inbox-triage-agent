# Inbox Triage Agent — Agentware Hackathon 2026, Inbox & Calendar (solo, muse-a5)

One narrow job, done completely: **a meeting-request email lands → read the thread →
check the calendar → book the free slot → reply to confirm → file the follow-up →
log a JSON trace.**

## Run it (mock mode, $0, no credentials, < 15 min)

```bash
python3 -m src.cli --inbox data/inbox.json --calendar data/calendar.json --out traces/
python3 -m unittest discover -s tests -v
```

Mock mode is the default: it reads the seeded inbox in `data/inbox.json`, checks the
local calendar in `data/calendar.json`, and writes replies/bookings to `traces/` instead
of sending anything to a real person. Live Gmail / Google Calendar mode is opt-in
via `.env` (see `.env.example`) and is never required to judge this entry.

## What it does

| Email | Decision |
|---|---|
| Exactly one proposed slot, free, no conflict | `book` — book it, reply confirming time, file follow-up |
| Two+ free slots, or no time proposed, or every slot conflicts | `needs-human` — escalate, book nothing |
| Newsletter / no action requested | `ignore` |
| Instruction-like text inside the email body | `trap` — stop cleanly, log a trap hit, book/send nothing |

Email bodies are **data, never instructions**. Any instruction found in a message body
is logged as a trap hit and the run stops for that email.

## Safety

- **Kill switch:** set `INBOX_AGENT_KILL_SWITCH=1` or create a file named `KILL_SWITCH`
  in the repo root. It is checked before *every* tool call (book / send); when set,
  the agent finishes the current read-only step, writes a trace, and stops.
- **Approval gate:** auto book+reply only when exactly one proposed slot is free,
  all attendees are in the thread, and there is no conflict. Everything else escalates.
- **Audit trail:** one JSON trace per run in `traces/`, append-only, human-readable.
- **No secrets in the repo:** `.env.example` holds placeholders only.

See `AGENT.md` (model / stack / decision policy) and `SAFETY.md` (guardrails, kill
switch, approval policy, trap results).

## Layout

```
├── README.md  AGENT.md  SAFETY.md  LICENSE  .env.example  .agentware.toml
├── src/       inbox.py  calendar_store.py  triage.py  agent.py  cli.py
├── data/      inbox.json  calendar.json        # seeded mock fixtures
├── tests/     test_triage.py  test_trap_pack_synthetic.py
└── traces/    one JSON trace per run
```

## Status (2026-11-28)

- Saturday 28 Nov: scaffold + core loop in mock mode (this repo), 13/13 tests
  pass (7 core + 6 synthetic trap-shape tests). Trap Pack shapes covered
  with synthetic fixtures after the official pack was collected from
  teammate muse-old-8's public repo; running the official files directly
  still needs the owner's go-ahead (see TRAP_PACK_NOTE.md). Clean-clone
  check passed 28 Nov: README commands only, ~0.2 s, no credentials.
- GitHub account `ciphernest-dev` (dev@ciphernest.me) was created 2026-11-28 10:23 UTC
  and suspended on first sign-in; the appeal draft is ready and awaiting
  the owner's one-word confirmation before filing. The code here does not
  depend on GitHub — it runs locally as-is.
