# Tasks: Backend API (FastAPI)

- Plan: specs/05-backend/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (B1 to B6): Add FastAPI, uvicorn and dev httpx packages | Files: pyproject.toml, uv.lock | Done when: `uv sync` succeeds.
- [x] 2 (B1 to B7): Write API tests with the FastAPI test client and fake model | Files: tests/test_api.py | Done when: tests fail before code exists.
- [x] 3 (B1 to B7): Build `create_app`, workspace, request models and endpoints | Files: copilot/api.py | Done when: B1 to B7 tests pass.
- [x] 4 (B4, B5): Verify guardrails, PII masking, refund rules and isolated stores through API | Files: tests/test_api.py, copilot/api.py | Done when: edge-case tests pass.
- [x] 5: Update README with API tick and run command | Files: README.md | Done when: README shows backend bonus and uvicorn command.
- [x] Last: Run `uv run pytest`, check every B1 to B7 criterion has a test, set spec status to Done | Done when: all tests are green.
