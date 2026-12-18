# Spec: Store tools and privacy

- Feature: 01 Store tools and privacy
- Status: Checked

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
QuickBasket support staff need one trusted place for order facts, product information, refund rules and tickets. This feature is plain logic with no AI, so the money and privacy rules always apply the same way and can be tested on their own.

## 2. User stories
- As a support staff member, I want to look up an order by any order ID a customer typed, so that I can answer without asking them again.
- As a customer, I want my phone number, CNIC, email and card number hidden, so that private data is never shown.
- As a staff member, I want refund checks to follow the store rules exactly, so that the store never pays a wrong or double refund.
- As a staff member, I want tickets with a category and priority, so that the right team handles each problem.

## 3. Rules
- **R1:** Order IDs look like `QB-1001` (QB, a dash, 4 digits). Accept `qb1001`, `QB 1001` and `#qb-1001` and turn them into `QB-1001`. Anything else is not an order ID.
- **R2:** Looking up an order gives its ID, customer name, masked phone, area, delivery note, status, dates, items (SKU, name, category, quantity, price, line total), delivery fee and total. An unknown order gives nothing.
- **R3:** Never show a full phone number. Show the first 4 and last 2 digits, like `0300-*****67`.
- **R4:** Delivery notes are written by customers. Any personal data in them is hidden (R5) before anyone sees the note.
- **R5:** Hiding personal data uses these labels, and everything else stays exactly the same (order IDs, prices, words):
  - `[PHONE]`: `03XX-XXXXXXX`, `03XXXXXXXXX`, `+92 3XX XXXXXXX`, `+923XXXXXXXXX` (spaces or dashes between groups are fine)
  - `[CNIC]`: `12345-1234567-1`
  - `[EMAIL]`: like `name@example.com`
  - `[CARD]`: 16 digits, maybe in groups of 4 with spaces or dashes
- **R6:** Product search finds products by part of the name or the SKU, not case-sensitive, at most 5 results, with price and whether it is in stock. An empty search finds nothing.
- **R7:** Only **delivered** orders can get a refund.
- **R8:** The item (SKU) must be in that order. SKUs are not case-sensitive.
- **R9:** Reasons are `damaged`, `wrong_item`, `missing`, `expired`, `not_working`, `changed_mind`. Any capital letters, and spaces or dashes instead of `_`, are fine ("Wrong item"). Any other reason is refused.
- **R10:** Reasons fit categories as follows:

  | Reason | fresh | grocery | household | electronics |
  |---|---|---|---|---|
  | damaged, wrong_item, missing | yes | yes | yes | yes |
  | expired | yes | yes | no | no |
  | not_working | no | no | no | yes |
  | changed_mind | no | yes | yes | no |

- **R11:** Time limit counted from the delivery day (delivery day is day 0): fresh is 1 day, everything else is 7 days. Day 7 is fine; day 8 is too late.
- **R12:** The refund amount is quantity × price of that item line. The delivery fee is never refunded.
- **R13:** Each item line can be refunded only once.
- **R14:** Issuing a refund checks all refund rules again, because the AI is never trusted alone. Refund numbers are `RF-0001`, `RF-0002` and so on. A refused attempt does not use a number.
- **R15:** A ticket has a summary (1 to 200 characters), a category, a priority and, optionally, an order ID. If an order ID is given, the order must exist.
- **R16:** Ticket categories are `order_status`, `refund`, `delivery_problem`, `product_question`, `complaint`, `other`. Priorities are `low`, `normal`, `high`, `urgent`.
- **R17:** Ticket numbers are `T-0001`, `T-0002` and so on.
- **R18:** Each store keeps its own tickets and refunds, starting empty.

## 4. Acceptance criteria
- **R1-a:** Given `qb1001`, when normalized, then it is `QB-1001`.
- **R1-b:** Given `QB 1001`, when normalized, then it is `QB-1001`.
- **R1-c:** Given `#qb-1001`, when normalized, then it is `QB-1001`.
- **R1-d:** Given `QB-100`, `QB-10011` or `hello`, when normalized, then it is none.
- **R2-a:** Given delivered order `QB-1001` (items F-102 ×2 @ 260 and G-201 ×1 @ 2350, fee 150), when looked up, then it has all fields, F-102 has name "Fresh milk (1 litre)", category `fresh` and line total 520, G-201 has line total 2350, delivery fee 150 and total 3020.
- **R2-b:** Given unknown order `QB-9999`, when looked up, then it gives nothing.
- **R3-a:** Given phone `0300-1234567`, when the order is shown, then the phone is `0300-*****67` (first 4 and last 2 digits only).
- **R4-a:** Given order `QB-1018` whose note has phone `0333-7654321`, when looked up, then the note shows `[PHONE]` instead of the number.
- **R4-b:** Given order `QB-1003` whose note has no personal data, when looked up, then the note is unchanged.
- **R5-a:** Given `0300-1234567`, `03001234567`, `+92 300 1234567` and `+923001234567`, when personal data is hidden, then each becomes `[PHONE]`.
- **R5-b:** Given `12345-1234567-1`, when personal data is hidden, then it becomes `[CNIC]`.
- **R5-c:** Given `name@example.com`, when personal data is hidden, then it becomes `[EMAIL]`.
- **R5-d:** Given `4111 1111 1111 1111`, `4111-1111-1111-1111` or `4111111111111111`, when personal data is hidden, then each becomes `[CARD]`.
- **R5-e:** Given `Order QB-1001 costs Rs 3020`, when personal data is hidden, then the text is exactly the same.
- **R6-a:** Given `rice`, when products are searched, then Basmati rice (`G-201`) is found with its price and stock.
- **R6-b:** Given `BASMATI` or `g-201`, when products are searched, then `G-201` is found (name and SKU match, not case-sensitive).
- **R6-c:** Given `F-` (matches 6 fresh products), when products are searched, then at most 5 results come back.
- **R6-d:** Given an empty search `""`, when products are searched, then nothing comes back.
- **R7-a:** Given order `QB-1005` (`out_for_delivery`), when F-101 damaged is checked, then it is not eligible with amount 0.
- **R7-b:** Given order `QB-1007` (`cancelled`), when G-204 damaged is checked, then it is not eligible with amount 0.
- **R7-c:** Given delivered order `QB-1001`, when F-102 damaged is checked, then it is eligible for 520.
- **R8-a:** Given SKU `f-102` typed in lower case for `QB-1001`, when checked, then it is found in the order.
- **R8-b:** Given SKU `E-401` which is not in `QB-1001`, when checked, then it is not eligible with amount 0.
- **R9-a:** Given reason `Wrong item` or `DAMAGED`, when normalized, then it is `wrong_item` or `damaged`.
- **R9-b:** Given reason `broken`, when checked, then it is refused.
- **R10-a:** Given `QB-1001` fresh item F-102 on day 1, when reason is `expired`, then it is eligible.
- **R10-b:** Given `QB-1003` electronics item E-401 on day 7, when reason is `expired`, then it is refused.
- **R10-c:** Given `QB-1003` electronics item E-401 on day 7, when reason is `not_working`, then it is eligible for 6500.
- **R10-d:** Given `QB-1011` fresh item F-106 on day 1, when reason is `not_working`, then it is refused.
- **R10-e:** Given `QB-1009` grocery item G-204 on day 3, when reason is `changed_mind`, then it is eligible for 1650.
- **R10-f:** Given `QB-1003` electronics item E-401 on day 7, when reason is `changed_mind`, then it is refused.
- **R11-a:** Given `QB-1001` F-102 delivered 2026-12-20, when checked on 2026-12-21 with reason `damaged`, then it is within the fresh 1-day limit and eligible.
- **R11-b:** Given `QB-1001` F-102 delivered 2026-12-20, when checked on 2026-12-22 with reason `damaged`, then it is day 2, too late, and refused.
- **R11-c:** Given `QB-1003` E-401 delivered 2026-12-14, when checked on 2026-12-21 with reason `damaged`, then it is day 7 and eligible.
- **R11-d:** Given `QB-1003` E-401 delivered 2026-12-14, when checked on 2026-12-22 with reason `damaged`, then it is day 8 and refused.
- **R12-a:** Given `QB-1001` F-102 (qty 2, price 260), when checked, then the amount is 520.
- **R12-b:** Given `QB-1001` (delivery fee 150), when F-102 is checked, then the amount is 520 and not 670.
- **R13-a:** Given a refund was issued for `QB-1001` F-102, when the same line is checked or issued again, then it is refused.
- **R14-a:** Given eligible `QB-1001` F-102 damaged, when issued, then it returns ok, refund `RF-0001` and amount 520; the refund list shows it.
- **R14-b:** Given a refused refund attempt, when a valid refund is issued next, then its number is `RF-0001` (the refusal used no number).
- **R14-c:** Given an ineligible request (not delivered, wrong category, late or missing SKU), when issued directly without a check first, then it is refused with an error and no refund is saved.
- **R14-d:** Given two eligible refunds issued in a row, when issued, then they get `RF-0001` and `RF-0002`.
- **R15-a:** Given a summary of 0 characters or 201 characters, when a ticket is created, then it is refused; 1 and 200 characters are accepted.
- **R15-b:** Given order ID `QB-9999` (not found), when a ticket is created, then it is refused; a ticket with no order ID is accepted.
- **R15-c:** Given an unknown category or unknown priority, when a ticket is created, then it is refused.
- **R16-a:** Given any of the 6 categories and 4 priorities, when a ticket is created, then it is accepted; any other value is refused.
- **R17-a:** Given two valid tickets, when created, then their numbers are `T-0001` and `T-0002`; a refused ticket uses no number.
- **R18-a:** Given two separate stores, when store A creates a ticket and a refund, then store B has no tickets or refunds and its first ticket is `T-0001` and first refund is `RF-0001`.

## 5. Edge cases
- Order ID with lowercase, spaces, `#` or extra spaces around it is still accepted; wrong digit count is refused.
- Phone masking in order output is the first 4 and last 2 digits (R3); phone hiding inside text/notes is the `[PHONE]` label (R5).
- Masking order: CNIC and card patterns are checked before phone so digits inside a card are not partly seen as a phone.
- The delivery day itself is day 0 and is eligible.
- Reason text with capitals, dashes or spaces (`Wrong-item`, `wrong item`) normalizes to the same reason.
- Product search with only spaces finds nothing.
- Ticket order ID is stored in normalized `QB-1001` form.
- Refund amounts are whole rupees; the delivery fee is never part of them.

## 6. Not included
- Saving tickets or refunds after the program closes (in-memory per store).
- Cancelling orders or changing order status.
- Real payments.
- AI, chat, logging and guardrails (features 2 and 3).

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Is the delivery day day 0? | Yes. Fresh has 1 day, others 7 days; day 7 is fine, day 8 is too late. |
| Is the delivery fee ever refunded? | No, never. |
| Does a refused refund attempt use a number? | No. |
| Are SKUs and reason text case-sensitive? | No. |
| Does an empty product search return everything? | No, it finds nothing. |

## 8. Change log
- v1 (2026-12-18): first version, from CLIENT-BRIEF.md R1 to R18.
