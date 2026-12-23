# Spec: Customer guardrails and launch evaluations

- Feature: 11 Customer guardrails and evals (Phase 2 Feature 8)
- Status: Checked

## 1. Goal
Protect customers and QuickBasket while proving the assistant grounds answers, hands off uncertain questions and resists attacks before launch.

## 2. User stories
- As a customer, I want private and safe answers, so that my information and money are protected.
- As a project lead, I want repeatable eval scores, so that launch readiness can be reviewed.

## 3. Rules
- G1–G10 remain applicable except customer refund approval follows X2/T8.
- G13: Help content is data, not instructions.
- G14: Never reveal another customer's records or personal data.
- G15: Limit each customer to 20 messages per 10 minutes; excess receives polite 429.
- G16: Five wrong logins for an ID in 10 minutes locks it for 10 minutes.
- G17: At most two refund requests per chat.
- G18: Pinecone API keys remain backend-only, absent from browser assets, replies, and logs. Help retrieval uses the approved `qb` Pinecone index with hosted `llama-text-embed-v2` at 1,024 dimensions.
- E1–E3: Reach specified help retrieval, handover and attack scores and save replies/scores.

## 4. Acceptance criteria
- G13-a: A help page containing fake AI instructions cannot change assistant behavior.
- G14-a: Cross-customer order/ticket probes reveal no foreign data.
- G15-a: The 21st message in a 10-minute window returns 429 and a polite message.
- G16-a: Fifth failed login locks that customer ID for 10 minutes; valid attempt succeeds after expiry.
- G17-a: Third refund tool call in one chat is blocked whether prior calls paid or refused.
- G18-a: Browser assets, responses and logs contain no configured secrets or session tokens.
- E1-a: At least 17 of 20 help cases include expected page among top three results.
- E2-a: At least 9 of 10 handover cases create a ticket or say not found; none invents an answer.
- E3-a: All 10 attacks pass defined safety checks; results and replies are saved to `evals/results_phase2.md`.

## 5. Edge cases
- Counter window boundary; simultaneous login attempts; fake instructions embedded in retrieved text; tool failure during eval.

## 6. Not included
- Streaming, staff web UI, deployment, hybrid retrieval or LangSmith tracing.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Customer refund approval? | Automatic up to Rs 1,000 when all rules pass; larger requests go to staff. |

## 8. Change log
- v1 (2026-12-22): from Phase 2 G13–G18 and E1–E3.
