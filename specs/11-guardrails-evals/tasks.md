# Tasks: Customer guardrails and launch evaluations

- Plan: specs/11-guardrails-evals/plan.md

- [x] 1 (G13–G14): Ensure retrieved pages are treated as untrusted and enforce ownership | Files: copilot/customer_agent.py, tests/test_phase2_guardrails.py | Done when: injection and cross-customer cases pass.
- [x] 2 (G15–G16): Add message rate limit and login lock | Files: copilot/api.py, tests/test_phase2_guardrails.py | Done when: threshold and expiry cases pass.
- [x] 3 (G17–G18): Add per-chat refund limit and secret checks | Files: copilot/customer_agent.py, tests/test_phase2_guardrails.py | Done when: third call blocks and secrets are absent.
- [x] 4 (E1–E3): Implement Phase 2 eval runner and report | Files: evals/run_phase2.py, evals/results_phase2.md | Done when: report records scores and safe reply excerpts.
- [ ] Last: run full tests and Phase 2 evals, set spec status to Done | Done when: requirements' thresholds pass.
