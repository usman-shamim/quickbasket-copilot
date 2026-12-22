# Plan: Customer web chat

- Spec: specs/10-customer-web-chat/spec.md

## 1. Approach
Build a small client that stores the opaque session token only for the active login and calls the FastAPI backend. Keep API keys server-side. Represent errors/loading explicitly and use responsive semantic controls.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| web/ | New | Customer login, chat and ticket views. |
| web/package.json | New | Frontend scripts and dependencies if a framework is selected. |
| tests/ | Changed | Browser-facing behavior checks as appropriate. |

## 3. Data
Browser session holds token, customer display name, chat ID, messages and sources. Never hold provider keys.

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| login | customer ID, last four | session/token or error | W1 |
| sendMessage | chat ID, message | reply/sources/ticket | W2–W4 |
| loadTickets | session token | own tickets | W5 |
| logout/newChat | current session/chat | cleared state | W7 |

## 5. Screens
Login screen; conversation screen with sources, ticket details and human handover; My tickets view.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| test_W1_login_failure_shown | W1 | web tests |
| test_W2_send_disables_and_shows_typing | W2 | web tests |
| test_W3_W4_sources_and_ticket_render | W3–W4 | web tests |
| test_W5_my_tickets_render | W5 | web tests |
| test_W6_human_handover | W6 | web tests |
| test_W7_new_chat_and_logout_clear_state | W7 | web tests |
| test_W8_mobile_layout_and_no_secrets | W8 | web tests |

## 7. Risks
- Keep API base URL configurable without including secrets in Vite client variables.
