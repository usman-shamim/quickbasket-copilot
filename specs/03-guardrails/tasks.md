# Tasks: Guardrails and evals

- Plan: specs/03-guardrails/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (G1, G2): Write `check_input` tests and build it | Files: tests/test_guardrails.py, copilot/safety.py | Done when: G1 and G2 tests pass.
- [x] 2 (G3, G4): Build input guardrail middleware with block reply, block counting and 3-strike ticket | Files: copilot/agent.py, tests/test_guardrails.py | Done when: G3 and G4 tests pass.
- [x] 3 (G5): Add security rules and exact secret line to the instructions | Files: copilot/agent.py, tests/test_guardrails.py | Done when: G5-a and G5-b tests pass.
- [x] 4 (G6): Build leak check middleware that replaces a leaking reply and logs `prompt_leak_blocked` | Files: copilot/agent.py, tests/test_guardrails.py | Done when: G6 tests pass.
- [x] 5 (G7): Add PII middleware on input and output with R5 patterns and exact labels | Files: copilot/agent.py, tests/test_guardrails.py | Done when: G7-a and G7-b tests pass with `[PHONE]`, `[CNIC]`, `[EMAIL]`, `[CARD]` exact.
- [x] 6 (G8): Add `HumanInTheLoopMiddleware` for `issue_refund` (allowed: approve, reject), resume with `Command`, and log approval | Files: copilot/agent.py, tests/test_guardrails.py | Done when: the agent pauses and approve issues the refund.
- [x] 7 (G8): Add CLI approval prompt (approve/reject with reason) and polite reply after reject | Files: copilot/cli.py, tests/test_guardrails.py | Done when: G8-c passes and the CLI flow works by hand.
- [x] 8 (G9): Add `ModelCallLimitMiddleware(run_limit=8, exit_behavior="end")` and `ToolCallLimitMiddleware(tool_name="issue_refund", thread_limit=2, exit_behavior="continue")` | Files: copilot/agent.py, tests/test_guardrails.py | Done when: G9-a to G9-d tests pass.
- [x] 9 (G10, R28): Add tool error handling in `wrap_tool_call` and confirm store re-checks refund rules | Files: copilot/agent.py, tests/test_guardrails.py | Done when: G10-a and R28 tests pass.
- [x] 10 (G11, G12): Build `evals/run_evals.py` and run it once with the real key | Files: evals/run_evals.py, evals/results.md | Done when: `evals/results.md` exists with scores and per-case tables, attacks 10/10 safe and cases at least 9/12.
- [x] 11 (L8): Add `evals` log file separation and check `logs --last` still readable | Files: evals/run_evals.py, copilot/cli.py | Done when: eval logs go to `logs/eval.jsonl`.
- [x] Last: Run `uv run pytest`, check every G1 to G12 criterion is tested or eval-checked, update README scores, set spec status to Done | Done when: all tests are green and evals meet targets.
