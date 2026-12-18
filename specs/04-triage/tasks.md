# Tasks: Ticket triage

- Plan: specs/04-triage/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [ ] 1 (R19): Write triage tests with the fake model | Files: tests/test_triage.py | Done when: tests run and fail before code.
- [ ] 2 (R19, R20, R21, R22, R23): Build `TicketTriage`, `apply_priority_rules` and `triage_message` | Files: copilot/triage.py | Done when: R19 to R23 tests pass.
- [ ] 3 (R19): Add the `triage "message"` CLI command | Files: copilot/cli.py, tests/test_triage.py | Done when: the command prints all six fields.
- [ ] 4 (R19): Add triage scoring to the eval runner | Files: evals/run_evals.py, evals/results.md | Done when: `evals/results.md` shows the triage score and category per case.
- [ ] 5: Run real evals, tick README Bonus: ticket triage and update eval scores | Files: README.md, evals/results.md | Done when: triage target at least 9/12 is met and README matches.
- [ ] Last: Run `uv run pytest`, check every R19 to R23 criterion has a test, set spec status to Done | Done when: all tests are green.
