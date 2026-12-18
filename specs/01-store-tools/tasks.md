# Tasks: Store tools and privacy

- Plan: specs/01-store-tools/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (S1, S2): Create the uv project and folders | Files: pyproject.toml, uv.lock, copilot/__init__.py, tests/, evals/, logs/ | Done when: `uv sync` works and `uv run pytest` runs with no errors.
- [x] 2 (S7): Write the setup tests | Files: tests/test_setup.py | Done when: tests run and fail for the right reasons.
- [x] 3 (S6): Build the scripted fake chat model | Files: tests/fakes.py | Done when: setup tests pass without a key or network.
- [x] 4 (S4): Build config settings | Files: copilot/config.py, tests/test_setup.py | Done when: `store_today()` returns `2026-12-21`, env settings are read, and `uv run python -m copilot.config` prints one real reply.
- [x] 5 (R5): Write masking tests and build `mask_pii` | Files: tests/test_store.py, copilot/safety.py | Done when: R5-a to R5-e tests pass.
- [x] 6 (R1): Write ID tests and build `normalize_order_id` | Files: tests/test_store.py, copilot/store.py | Done when: R1-a to R1-d tests pass.
- [x] 7 (R2, R3, R4): Write order tests and build `Store`, `get_order` | Files: tests/test_store.py, copilot/store.py | Done when: R2 to R4 tests pass.
- [x] 8 (R6): Write product tests and build `find_products` | Files: tests/test_store.py, copilot/store.py | Done when: R6-a to R6-d tests pass.
- [x] 9 (R7 to R13): Write refund check tests and build `check_refund` | Files: tests/test_store.py, copilot/store.py | Done when: R7 to R13 tests pass.
- [x] 10 (R14): Write issue tests and build `issue_refund` and `list_refunds` | Files: tests/test_store.py, copilot/store.py | Done when: R14-a to R14-d tests pass.
- [x] 11 (R15, R16, R17): Write ticket tests and build `create_ticket` and `list_tickets` | Files: tests/test_store.py, copilot/store.py | Done when: R15 to R17 tests pass.
- [x] 12 (R18): Write separate-store test | Files: tests/test_store.py | Done when: R18-a passes and two stores share nothing.
- [ ] Last: Run `uv run pytest`, check every R1 to R18 criterion has a test, set spec status to Done | Done when: all tests are green.
