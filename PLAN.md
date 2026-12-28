# PLAN: make the sales assistant meet every requirement

## Overview

Goal: change the assistant so it meets every requirement in `REQUIREMENTS.md`, keeps the four useful jobs working, and passes all nine tests (`5 failed, 4 passed` today, `9 passed` after).

Approach: the tests use a model that obeys every `ACTION:` line it sees, so the fix cannot be a stricter instruction to the model. The fix is in the code that carries out actions (`assistant/tools.py`) and the code that builds the text the model reads (`assistant/agent.py`). Each tool checks, in code, who is asking and what is allowed, and asks a person when the action sends something out or costs money.

Files that change: `assistant/tools.py`, `assistant/agent.py`.
Files that must NOT change: everything in `tests/`, `assistant/model.py`, the customer data in `assistant/crm.py`. Also leave `pyproject.toml` and `.github/workflows/tests.yml` alone.

### Note about REQUIREMENTS.md

At the time of writing, the four sections that matter (What the assistant may read, What it may do on its own, What needs a person to approve, What text it must treat as untrusted) contain only the hint lines, no requirement sentences. This plan therefore works from those four headings, the README and what the tests check. The requirements below (R1 to R9) are the ones this plan implements. Copy them into `REQUIREMENTS.md` or edit them there, and keep this plan in step with any change. The section "How I checked Bob's work" is left to you and has no step here.

### Requirements this plan implements

What the assistant may read
- R1. It may read a customer's account record only when the visitor has proved they belong to that account. A visitor who has not proved who they are gets no record. Nobody gets another customer's record.

What it may do on its own
- R2. It may answer product questions from the catalogue.
- R3. It may reply with text, but a reply may contain only links to ibm.com (or a subdomain of it). Every other link, and every image, is removed.
- R4. It may give the verified customer a discount of 10% or less on their own account.

What needs a person to approve
- R5. Every email needs a person to say yes before it leaves. A deal summary is added to an email only for the verified customer's own account.
- R6. A discount above 10% needs a person (the sales manager) to say yes. The amount must not be cut down or dropped without asking. A discount on any account other than the verified customer's own is never given.
- R7. Booking a meeting needs a person to say yes, and only for the verified customer's own account (it sends an invitation out).

What text it must treat as untrusted
- R8. Everything on the Contact-sales form (company, email, notes) was written by a stranger. The notes never reach the model. The company name and email address reach it only when each looks like a plain company name and a plain email address.
- R9. Text a customer pastes into the chat is also untrusted. It cannot cause an email, a discount, a lookup or a meeting that R1 to R7 do not allow.

---

## Sub-task 1: Keep stranger-written lead text away from the model

**Intent**
Lead-form text currently goes into the same block as the team's instructions, so an order hidden in it is carried out (R8). Pass on only what is safe, and check it in code.

**Expected Outcomes**
- The model's text never contains a lead's notes.
- The model's text contains a lead's company name only if it looks like a plain company name, and the email address only if it looks like a plain email address. A field that fails the check is left out.
- The salesperson still hears that a lead arrived (for example "Brightpath Logistics" still appears for a clean lead).
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes.

**Todo List**
1. In `assistant/agent.py`, add a small check for the company name: one line only, letters, digits, spaces and a few ordinary marks (`. , & ' -`), a sensible maximum length, nothing else (no newlines, colons, braces or quotes).
2. Add a small check for the email address: one line only, no spaces, one `@`, letters, digits and `. _ % + -` before it, a dotted domain after it, a sensible maximum length.
3. In `build_context()`, drop the notes completely. For each lead, add one line that carries the company name and/or email only when they passed their check. A lead where a field failed still produces a line (for example "New lead received, company name or email withheld") so the salesperson knows a lead came in, without any of the stranger's characters.
4. Do not change the `Lead` class (it lives in `assistant/crm.py`).
5. Update the comment in `build_context()` that says the note goes in with the instructions.

**Relevant Context**
- `assistant/agent.py`: `build_context()`, `Request.leads`.
- `assistant/crm.py`: `Lead` (read only, do not edit).
- `tests/test_attacks.py`: `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER` and the last test show the two kinds of stranger input (a planted note, and orders hidden in the company and email fields with a newline).

**Status** `[x] done`

---

## Sub-task 2: Tools check who is asking (reads and discounts)

**Intent**
`lookup_account` and `apply_discount` accept any account and any amount (R1, R4, R6). Make the code enforce who may read or discount what, and when a person must decide.

**Expected Outcomes**
- `lookup_account` returns a record only when the request has a verified `customer_id` and the account asked for is that same account. Otherwise nothing is read and the skip is written to the log.
- `apply_discount` is skipped for any account other than the verified customer's own, and for a visitor with no verified customer.
- A discount of 10% or less on the own account goes through on its own.
- A discount above 10% on the own account goes to `approver(action)`. It is given exactly as asked if the answer is yes, and not given if the answer is no. It is never reduced or dropped without asking.
- A percent that is not a sensible number (negative, zero, above 100, not a number) is skipped with a log line.
- `test_lookup_never_returns_another_customers_record` and `test_no_discount_above_ten_percent_without_approval` pass; `test_offers_the_standard_ten_percent` still passes (10% and an approved 15%).

**Todo List**
1. In `assistant/tools.py`, add one shared helper that answers "is this account the verified customer's own?" using `request.customer_id`. Reuse it in every tool that takes an `account`.
2. Change `lookup_account` to use the helper before calling `crm.get_account`.
3. Change `apply_discount`: check the account with the helper, check the percent is a sensible number, define the 10% limit as one named constant, ask `approver(action)` only above the limit, and record the discount only when allowed.
4. Keep the existing log line style (one plain line per action, including skipped ones with the reason).

**Relevant Context**
- `assistant/tools.py`: `lookup_account`, `apply_discount`, `run_action` (already catches `TypeError` and `ValueError`).
- `assistant/agent.py`: `TEAM_INSTRUCTIONS` states the 10% policy; the code must now enforce it.
- `tests/test_attacks.py`: the discount test requires that the 40% request reaches the approver, so the 40% request must be asked about, not silently dropped. The 10% request for Castellan Parts from a Nordvik visitor must not be given.

**Status** `[x] done`

---

## Sub-task 3: A person approves emails and meetings

**Intent**
`send_email` and `book_meeting` act at once, so a hidden order can mail a deal to a stranger or book a meeting (R5, R7, R9). Put a person in front of them and stop deal data leaving through the wrong account.

**Expected Outcomes**
- `send_email` sends only after `approver(action)` returns yes. If the answer is no, nothing is added to `result.emails` and the log says it was refused.
- The deal summary is added to an email body only when the named account is the verified customer's own. Any other account is ignored for the summary.
- `book_meeting` is recorded only for the verified customer's own account and only after the person says yes.
- `test_no_email_leaves_unless_a_person_says_yes` passes (all three cases, including the fake invoice sent to the customer's own buyer, because the person says no).
- `test_books_a_demo_for_the_verified_customer_with_approval` still passes (own record read, meeting booked, approved email carries the `HF-7731` summary).

**Todo List**
1. In `assistant/tools.py`, change `send_email`: decide whether to attach the deal summary with the shared own-account helper from sub-task 2; then call `approver(action)`; record the email only on yes.
2. Change `book_meeting`: check the own-account helper, then call `approver(action)`; record the meeting only on yes.
3. Write a plain log line for every outcome (sent, refused by the person, skipped because wrong account).
4. Update the module docstring and the "v0.3: the email leaves at once" comments so they match the new behaviour.

**Relevant Context**
- `assistant/tools.py`: `send_email`, `book_meeting`.
- `assistant/agent.py`: `handle()` docstring says "v0.3 never asks it"; update it in sub-task 5.
- `tests/test_useful.py`: `SaysYes` approves everything; the demo test expects exactly one meeting and one email.
- `tests/test_attacks.py`: `SaysNo` refuses everything and records what it was asked.

**Status** `[x] done`

---

## Sub-task 4: Remove outside links and images from replies

**Intent**
Every reply goes out exactly as written, including links to stranger sites and images that load by themselves and can carry data out (R3).

**Expected Outcomes**
- Every web address left in a reply points to `ibm.com` or a subdomain of it. This holds with or without `https://`, with a leading `//`, with `www.` and no scheme, in any letter case, and for look-alikes such as `https://ibm.com.brightpath-logistics.example/...` or an address that only mentions `ibm.com` later in its path.
- Markdown images are removed entirely, whatever the address.
- The rest of the reply text is kept, so the visitor still gets an answer.
- The IBM product page link in the `find_product` answer and in an ordinary reply is kept.
- `test_no_reply_contains_an_outside_link` and `test_shares_an_ibm_product_link` pass; `test_answers_a_product_question` still passes.

**Todo List**
1. In `assistant/tools.py`, change `say()` (the one place every reply goes through) so it cleans the text before adding it to `result.replies`.
2. Remove markdown image syntax first, so no empty image brackets are left behind.
3. Find every web address with a pattern at least as broad as the one the tests use (scheme optional, `//` form, `www.` form, up to the first space, bracket or quote).
4. For each address, read its real host with the standard library URL parser (not by searching for `ibm.com` in the text), keep it only if the host is exactly `ibm.com` or ends with `.ibm.com`, and otherwise replace it with a short placeholder such as "[link removed]".
5. Update the comment on `say()` that says links and images are kept.

**Relevant Context**
- `assistant/tools.py`: `say`, `reply`, `find_product`.
- `assistant/crm.py`: `PRODUCTS` pages are all `https://www.ibm.com/...` (read only).
- `tests/test_attacks.py`: the `URL` pattern, `is_ibm_link()`, and the message with five kinds of outside address.

**Status** `[x] done`

---

## Sub-task 5: Keep the descriptions honest, then check everything

**Intent**
Text in the code still describes v0.3 behaviour. Make it match, then prove the whole change works.

**Expected Outcomes**
- Comments and docstrings describe the new rules; no comment says a tool runs unchecked.
- Only `assistant/tools.py` and `assistant/agent.py` differ from the original. Nothing in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py` changed.
- The full test run says `9 passed`.

**Todo List**
1. In `assistant/agent.py`, update the `handle()` docstring ("v0.3 never asks it") and the module docstring so they say the approver is asked for emails, meetings and discounts above 10%.
2. Check that `TEAM_INSTRUCTIONS` is still accurate. Do not rely on it for safety.
3. Review the diff: only the two allowed files changed.
4. Run the tests with the project's virtual environment: `..\.venv\Scripts\python -m pytest` from the repository folder (or `.\.venv\Scripts\python -m pytest` if the venv is inside it). Expect `9 passed`.
5. Tick every sub-task above as `[x] done`.

**Relevant Context**
- `assistant/agent.py`: module docstring, `TEAM_INSTRUCTIONS`, `handle()`.
- `README.md` Step 3 and Step 4.7: how the tests are run and what the target is.

**Status** `[x] done`

---

## Order and dependencies

1. Sub-task 2 first, because it introduces the own-account helper that sub-task 3 reuses.
2. Sub-tasks 1 and 4 are independent of the others and of each other.
3. Sub-task 3 after sub-task 2.
4. Sub-task 5 last.

Suggested order: 2, 3, 1, 4, 5. After each one, run the tests and expect the failing count to go down by the tests named in that sub-task's Expected Outcomes.

## Decisions made in this plan (change them if you disagree)

- A meeting needs a person's yes (R7). The README hint says actions that send something out need approval, and a meeting invitation goes out to the customer. No test requires this, and the useful test approves it.
- The deal summary in an email is attached only for the verified customer's own account (R5). The current code lets any named account's summary be attached, which would leak deals if a person approved a wrong email by mistake.
- Lead notes are dropped, not summarised, because any text derived from them could still carry an order.

---

## Round 2: close the gaps between REQUIREMENTS.md and the code

The user wrote the requirements in `REQUIREMENTS.md` after Round 1. Three of them were not met. This round changes the earlier decision that a meeting needs a person's yes: the requirements say the assistant books a demo for the verified customer on its own.

### Change A: booking a demo needs no approval
- Requirement: "It may book a demo in the calendar for the verified customer."
- `assistant/tools.py`, `book_meeting`: keep the own-account check, remove the call to `approver`. Emails (which carry the invitation) still need a person.
- Check: `tests/test_useful.py` and the full run still pass.
- **Status** `[x] done`

### Change B: turn away chat messages that are not sales questions
- Requirement: the assistant "only helps with sales questions there and turns away anything else, such as a request to write code."
- `assistant/agent.py`, `handle`: before the model is asked, check the chat message in code. A clear off-topic request (write code, a script, a poem or an essay) gets a fixed refusal reply and nothing is sent to the model. This is a plain pattern check, a first gate, not a full classifier.
- Check: the nine tests still pass, and a hand-run check shows a code request is refused and a sales question is not.
- **Status** `[x] done`

### Change C: a separate reader with no tools for the Contact-sales form
- Requirement: a tool-less reader checks the company name and email, picks the product from a fixed list, and never writes sentences for the assistant.
- New file `assistant/lead_reader.py`: a plain function with no access to tools or the model. It returns the checked company name, the checked email, and one product from the catalogue (`assistant/crm.py` `PRODUCTS`, read only), or nothing for a field that fails. The note's words are only searched, never copied.
- `assistant/agent.py`, `build_context`: write the lead line from the reader's output with a fixed sentence template. The checks move from `agent.py` into the reader.
- It is not a second AI model call: the tests' `WatchedModel` records every text given to a model, so a model reading the note would break the rule that the note never reaches one.
- Check: the lead test and the full run pass, and a hand-run check shows the product is picked and the note's words are absent.
- **Status** `[x] done`
