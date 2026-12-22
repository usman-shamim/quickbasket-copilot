# Tasks: Customer assistant and backend

- Plan: specs/08-customer-assistant/plan.md

- [ ] 1 (A1–A3): Implement customer loading, login and session context | Files: copilot/customer_agent.py, copilot/api.py, tests/test_api.py | Done when: login masking and session identity tests pass.
- [ ] 2 (A4–A7): Add the eight tools and isolated memory | Files: copilot/customer_agent.py, tests/test_customer_agent.py | Done when: tool count, ownership and memory tests pass.
- [ ] 3 (A8–A10): Add backend endpoints, auth and CORS | Files: copilot/api.py, tests/test_api.py | Done when: documented response and auth cases pass.
- [ ] 4 (A11–A12): Add graceful failures and customer-safe logging | Files: copilot/api.py, copilot/customer_agent.py, tests/test_api.py | Done when: error path is safe and token is absent from logs.
- [ ] Last: run `uv run pytest`, set spec status to Done | Done when: all tests are green.
