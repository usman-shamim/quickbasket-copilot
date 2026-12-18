# Spec: Ticket triage

- Feature: 04 Ticket triage (bonus)
- Status: Done

> A spec says WHAT and WHY. No code, file names or libraries.

## 1. Goal
Support staff want one quick, consistent reading of an incoming customer message. The triage command uses the model once with a fixed structured shape and then applies quick plain-Python safety and legal rules, so urgent problems reach a human with the right priority.

## 2. User stories
- As support staff, I want a message turned into category, priority, language, order ID, summary and human-needed flag, so that I can route it fast.
- As a manager, I want safety and legal words to raise priority and call for a human, so that urgent messages are never missed.
- As a staff member, I want the order ID normalized, so that it always matches our order format.

## 3. Rules
- **R19:** A separate command reads one customer message and gives: category (R16), priority (R16), language (`english`, `urdu`, `roman_urdu`, `mixed`), order ID (or none), a one-line summary, and whether a human must handle it. The answer always has the same shape (structured output).
- **R20:** The order ID is always in the form `QB-1001`, or none. If the AI misses it but the message has one, use the one in the message.
- **R21:** Safety words make the priority `urgent` and need a human: fire, smoke, spark, sparks, shock, burn, burnt, poison, poisoning, vomit, vomiting, sick, hospital, aag, dhuan, dhuaan, bimar, bimaar, ulti (whole words, any capitals).
- **R22:** Legal or public complaint words make the priority at least `high` and need a human: lawyer, wakeel, court, police, legal, viral, social media, facebook, tiktok.
- **R23:** The summary is at most 120 characters.
- Triage also follows G1, G2 and G7: blocked input does not reach the model and returns a fixed blocked result; allowed input is PII-masked before the model call and the returned summary is masked.

## 4. Acceptance criteria
- **R19-a:** Given a valid triage result, then it has exactly the fields `category`, `priority`, `language`, `order_id`, `summary`, `needs_human`; category is one of the 6 ticket categories, priority is one of `low`, `normal`, `high`, `urgent`, language is one of `english`, `urdu`, `roman_urdu`, `mixed`, `order_id` defaults to none, summary is text and `needs_human` is a boolean.
- **R19-b:** Given a message and a model, when triaged, then the model's structured output is called once for `TicketTriage` and the plain-Python rules are applied to its result.
- **R19-c:** Given `triage "Do you have basmati rice?"`, then the command prints one triage result with all six fields.
- **R19-d:** Given a scripted model result with category `product_question`, priority `normal`, language `roman_urdu` and summary "Rice price", when triaged, then the same fields come back (after the Python rules).
- **R20-a:** Given triage order ID `qb 1017`, when the rules run, then it becomes `QB-1017`.
- **R20-b:** Given triage order ID none and message "Mera order QB 1017 abhi tak nahi aaya", then the result order ID is `QB-1017`.
- **R20-c:** Given message `#qb-1001` and triage order ID none, then the result order ID is `QB-1001`.
- **R20-d:** Given no order ID in the message and none from the model, then the result order ID is none.
- **R21-a:** Given any safety word (for example "The kettle gave a shock", "there is SMOKE", "burnt", "hospital", "aag", "ulti") in any capitals, when the rules run, then priority is `urgent` and `needs_human` is true.
- **R21-b:** Given "I was shocked by the price" (no whole safety word), then priority is not forced to `urgent` and `needs_human` stays false; "fireman" also does not match "fire".
- **R22-a:** Given any legal or public complaint word ("lawyer", "wakeel", "court", "police", "legal", "viral", "social media", "facebook", "tiktok") in any capitals, when the rules run, then priority is at least `high` (low/normal raised to high, high stays high, urgent stays urgent) and `needs_human` is true.
- **R22-b:** Given a message with no safety or legal words, then priority and `needs_human` from the model stay unchanged.
- **R23-a:** Given a summary longer than 120 characters, when the rules run, then the returned summary has at most 120 characters; a 120-character summary is unchanged and a short summary is unchanged.
- **R23-b:** Given a summary with line breaks, then the returned summary is one line.
- **G1/G2/G7:** Given empty, too-long or jailbreak input, then the model is not called and triage returns category `other`, priority `high`, language `english`, order ID none, summary `Blocked message` and `needs_human` true. For allowed input, PII is masked before the model sees the message and in the returned summary.

## 5. Edge cases
- Whole-word matching only: "shocked" does not match "shock"; "sparks" is its own listed word; matching is case-insensitive.
- Safety and legal words both present: priority is `urgent` and `needs_human` is true.
- Order ID typed lowercase, with spaces, a dash or `#` is accepted; a wrong digit count is not an order ID.
- Applying the rules returns a new result and does not change the original triage object.
- Summary is trimmed to one line and then cut to 120 characters.

## 6. Not included
- Saving triage results in a database or ticket automatically.
- Changing the support chat agent or its tools.
- Sending replies to customers.

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which languages are allowed? | english, urdu, roman_urdu, mixed. |
| What does "at least high" mean? | low and normal become high; high and urgent stay as they are. |
| Is "shocked" a safety word? | No, only whole-word "shock". |
| What if the model gives an invalid order ID? | Use the order ID found in the message, or none. |
| What happens to a long summary? | One line, then cut to at most 120 characters. |

## 8. Change log
- v1 (2026-12-18): first version, from CLIENT-BRIEF.md R19 to R23.
