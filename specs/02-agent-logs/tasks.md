# Tasks: Support chat agent and logs

- Plan: specs/02-agent-logs/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (L1, L2, L4): Write log tests and build `log_event` | Files: tests/test_logs.py, copilot/logs.py | Done when: L1, L2, L4 tests pass.
- [x] 2 (L7): Write summary tests and build `summarize_logs` | Files: tests/test_logs.py, copilot/logs.py | Done when: L7-a and L7-b tests pass.
- [x] 3 (R24): Write agent/tool tests and build `TOOL_NAMES` and the five tools | Files: tests/test_agent.py, copilot/agent.py | Done when: R24 tests pass with the fake model.
- [x] 4 (R25): Build instructions from `data/policies.md` and R25 behaviours | Files: copilot/agent.py, tests/test_agent.py | Done when: R25-a test passes.
- [x] 5 (R26): Add checkpointer memory and per-chat isolation | Files: copilot/agent.py, tests/test_agent.py | Done when: R26-a and R26-b tests pass.
- [x] 6 (L5, R28): Add tool logging and error-safe tool wrappers with `wrap_tool_call` middleware | Files: copilot/agent.py, tests/test_logs.py, tests/test_agent.py | Done when: L5 and R28 tests pass.
- [x] 7 (R27, L8): Build the CLI `chat` and `logs` commands | Files: copilot/cli.py, tests/test_agent.py, tests/test_logs.py | Done when: chat shows tool steps, `new` and `exit` work, `logs` and `logs --last N` print correctly.
- [x] 8 (L3): Log `message_in`, `message_out` and `tool_call` events in the agent run | Files: copilot/agent.py, tests/test_agent.py | Done when: an agent run produces the three events with the right levels.
- [x] 9 (R29): Confirm the model comes only from settings and tests use the fake model | Files: copilot/config.py, tests/test_agent.py | Done when: tests pass without `.env` or network and no model name or key is in code.
- [ ] Last: Run `uv run pytest`, check every R24 to R29 and L1 to L8 criterion has a test, set spec status to Done | Done when: all tests are green.
