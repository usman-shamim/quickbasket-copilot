# Tasks: Tickets and staff desk

- Plan: specs/09-tickets-staff-desk/plan.md

- [x] 1 (T1–T3): Add SQLite schema, persistence and status transitions | Files: copilot/tickets.py, copilot/store.py, tests/test_tickets.py | Done when: restart and transition cases pass.
- [x] 2 (T4–T7): Add handover detection, deduplication and triage | Files: copilot/tickets.py, copilot/triage.py, tests/test_tickets.py | Done when: required reasons, priorities and duplicate notes pass.
- [x] 3 (T8–T10): Add refund thresholds and customer-safe views | Files: copilot/tickets.py, copilot/store.py, tests/test_tickets.py | Done when: threshold, ownership and privacy cases pass.
- [x] 4 (T11–T13): Add staff terminal actions and events | Files: copilot/cli.py, copilot/tickets.py, tests/test_tickets.py | Done when: staff decisions recheck rules and customer privileges are absent.
- [x] Last: run `uv run pytest`, set spec status to Done | Done when: all tests are green.
