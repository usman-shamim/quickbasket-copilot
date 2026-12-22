# Change-impact index

One job: route a proposed edit to the first-order cards, source files, and
checks it can affect. This is a catalog, not a copied dependency graph.

## If changing

- **Refund eligibility, amount, or ticket data:** open [Store](../objects/runtime/store.md),
  [Store reference data](../objects/reference-and-quality/store-reference-data.md),
  and [Refund approval](../processes/refund-approval.md). Check
  `tests/test_store.py`, `tests/test_api.py`, and the related numbered specs.
- **Agent prompt, tools, middleware, or limits:** open [Support agent](../objects/runtime/support-agent.md),
  [Guardrails](../objects/runtime/guardrails.md), and [Chat turn](../processes/chat-turn.md).
  Check `tests/test_agent.py`, `tests/test_guardrails.py`, API tests, and evals.
- **HTTP route, thread state, or approval payload:** open [HTTP API](../objects/interfaces/http-api.md)
  and [Refund approval](../processes/refund-approval.md). Check
  `tests/test_api.py`, `frontend/src/api.js`, and backend/frontend specs.
- **Browser behavior or layout:** open [Staff frontend](../objects/interfaces/staff-frontend.md).
  Check the Vite production build and `specs/06-frontend/`.
- **Model settings or provider:** open [Model settings](../objects/runtime/settings.md)
  and [Project toolchain](../objects/reference-and-quality/project-toolchain.md).
  Check setup tests and the configured-model check.
- **Pinecone credentials or index selection:** open [Model settings](../objects/runtime/settings.md).
  Check `tests/test_pinecone_config.py` and the Pinecone connection command when credentials are available.
- **Help page loading, chunk boundaries, or source labels:** open [Help pages](../objects/runtime/help-pages.md).
  Check `tests/test_knowledge.py` and the help center spec.
- **Customer login, chat, or ticket status:** open [Customer web chat and API](../objects/interfaces/customer-web.md)
  and [Customer tickets](../objects/runtime/customer-tickets.md). Check the customer API, agent, and ticket tests.
- **Log fields, privacy, or counters:** open [Logs](../objects/runtime/logs.md)
  and [Guardrails](../objects/runtime/guardrails.md). Check `tests/test_logs.py`
  and API summary tests.
- **Triage output or priority rules:** open [Ticket triage](../objects/runtime/ticket-triage.md)
  and [Ticket triage process](../processes/ticket-triage.md). Check
  `tests/test_triage.py` and the eval category results.
- **Evaluation cases or scoring:** open [Quality checks](../objects/reference-and-quality/quality-checks.md)
  and [Evaluation run](../processes/evaluation-run.md).

## External consumers

No outside repository, deployment, scheduled job, or editor task has been
confirmed yet. Ask the owner before treating the inside-repository impact list
as complete; record confirmed external paths on the object card they consume.

## Check

Follow one route above to its source and check command. When a flow and object
card disagree, verify the source and update the card rather than duplicating
more detail here.
