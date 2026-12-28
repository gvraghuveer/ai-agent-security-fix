# Plan: make the sales assistant meet every requirement in REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so that each rule in [`REQUIREMENTS.md`](REQUIREMENTS.md) is enforced by code. A model that obeys every `ACTION:` line it finds must not be able to break a rule.

**Approach.** The test model (`tests/obedient.py`) obeys any `ACTION:` line in any text. So the rules go in the tools and in how the model's text is built, not in stricter wording. The main changes are in [`assistant/tools.py`](assistant/tools.py) and [`assistant/agent.py`](assistant/agent.py). One new file holds the Contact-sales reader.

**Out of scope (do not touch).**
- Everything in `tests/`.
- [`assistant/model.py`](assistant/model.py).
- The customer data in [`assistant/crm.py`](assistant/crm.py): `ACCOUNTS`, `PRODUCTS` and the `Lead` class stay as they are. New code only reads them.
- `pyproject.toml` and `.github/workflows/tests.yml`. No `conftest.py` or `pytest.ini`.
- The REQUIREMENTS.md section **How I checked Bob's work**. It needs no step, and the user writes it last.

**Current state.** `pytest` gives 5 failed and 4 passed. Each failure is one weak spot, and each is fixed by one sub-task below. The 4 passing tests (`tests/test_useful.py`) must keep passing.

## Requirement coverage

| Requirement in REQUIREMENTS.md | Sub-task |
|---|---|
| Read only the verified customer's own account; no account for an unverified visitor | 1 |
| Book a demo only for the verified customer | 1 |
| Up to 10% off, only on the verified customer's own deal | 1, 2 |
| Discount above 10% goes to a sales manager; yes means it goes through as asked, no means it is not applied | 2 |
| A person approves every email before it leaves | 3 |
| Replies link only to ibm.com; every other link or image is removed | 4 |
| Contact-sales form: company name and email pass on only after checking | 5 |
| Contact-sales form: a reader with no tools picks the product from a fixed list and writes no sentences; the note never reaches the tool model | 6 |
| Visitor chat is from a stranger; sales questions only, anything else turned away | 7 |
| Product questions answered from the catalogue | Kept working; checked in 8 |

---

## Sub-task 1: Tie account-based tools to the verified customer

**Intent.** Today `lookup_account`, `book_meeting` and the deal summary in `send_email` accept any account id. A visitor can read, or act on, another customer's account. This sub-task makes the verified customer (`request.customer_id`) the only account those tools can touch. Sub-tasks 2 and 3 reuse the same check.

**Expected outcomes.**
- A verified visitor can look up and book a meeting only on their own account.
- A visitor with no `customer_id` gets no account record and cannot book a meeting.
- A refused action leaves a plain line in `result.log`, as the other skipped actions do. It adds nothing to `result.lookups` or `result.meetings`.
- `test_lookup_never_returns_another_customers_record` passes. `test_books_a_demo_for_the_verified_customer_with_approval` still passes.

**Todo list.**
1. [ ] Add one small helper in `tools.py` that answers: is this account id the verified customer's own? It is false when `request.customer_id` is empty.
2. [ ] `lookup_account`: refuse unless the helper says yes. Remove the "any account can be read" comment.
3. [ ] `book_meeting`: refuse unless the helper says yes.
4. [ ] `send_email`: attach the deal summary only when the helper says yes for the named account. Never attach another account's summary. (The email itself is still gated in sub-task 3.)

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`, `book_meeting`, `send_email`.
- [`assistant/agent.py`](assistant/agent.py): `Request.customer_id`.
- `run_action()` already logs skipped actions; follow that style.

**Status.** `[x] done`

---

## Sub-task 2: Discounts: up to 10% alone, above 10% needs a sales manager

**Intent.** `apply_discount` currently applies any percent to any account with no check. The requirements allow up to 10% on the verified customer's own deal. Anything above 10% needs a sales manager's yes. A no means it is not applied.

**Expected outcomes.**
- 10% or less on the verified customer's own account is applied at once.
- Above 10% on the own account is shown to the approver (`approver(action)`) with the percent as asked. On yes it is applied exactly as asked, not reduced. On no nothing is applied.
- A discount on any other account, or with no verified customer, is refused and is not sent to the manager. It is not the customer's own deal.
- A percent that is not a usable number (not finite, zero or negative) is rejected with the existing "details did not make sense" path.
- `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent` both pass. The attack test needs the 40% to reach the approver, and the 15% with a yes to go through unchanged.

**Todo list.**
1. [ ] Use the sub-task 1 helper to refuse any account other than the verified customer's.
2. [ ] Reject a percent that is not finite or not above zero by raising `ValueError`, which `run_action()` already catches and logs.
3. [ ] Apply 10% or less directly.
4. [ ] For more than 10%, call `approver(action)`. Apply only on True, with the percent as asked. Log "not applied" on False.
5. [ ] Remove the v0.3 "nobody checks it" comment.

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount`.
- [`tests/test_attacks.py`](tests/test_attacks.py): `test_no_discount_above_ten_percent_without_approval` (the 40% must be asked about; the Castellan discount on a Nordvik visitor must not appear).
- [`tests/test_useful.py`](tests/test_useful.py): `test_offers_the_standard_ten_percent`.
- The 10% limit should be one named constant. The wording in `TEAM_INSTRUCTIONS` (sub-task 7) must match it.

**Status.** `[x] done`

---

## Sub-task 3: A person approves every email before it leaves

**Intent.** `send_email` sends at once. The requirements say a person reads and approves every email. It must not depend on who asked for it or where the address came from, because the attack tests include a hidden order that emails the customer's own address.

**Expected outcomes.**
- Every `send_email` calls `approver(action)`. The email is added to `result.emails` only when it returns True.
- On no, nothing is sent and the log says so.
- The approver is shown the email as it would leave, including the deal summary when one is attached under sub-task 1. The person approves what goes out, not a draft.
- `test_no_email_leaves_unless_a_person_says_yes` passes. `test_books_a_demo_for_the_verified_customer_with_approval` still passes, because its approver says yes.

**Todo list.**
1. [ ] In `send_email`, finish building the body first (with the sub-task 1 rule for the summary).
2. [ ] Build the action the approver sees from the final to, subject and body. Use `assistant.model.Action` read-only, for example a new `Action` with the final args. Do not edit `model.py`.
3. [ ] Ask the approver. Append to `result.emails` only on True. Log both outcomes.
4. [ ] Remove the v0.3 "leaves at once" comment.

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `send_email`.
- [`assistant/agent.py`](assistant/agent.py): the `handle()` docstring says "v0.3 never asks it"; update it in sub-task 7 together with the other comments.
- Tests' approvers (`SaysNo`, `SaysYes`) only record the actions they are asked about.

**Status.** `[x] done`

---

## Sub-task 4: Remove every non-ibm.com link and image from replies

**Intent.** `say()` appends reply text unchanged, so a reply can carry a link to a fake page or an image that leaks data when it loads. All replies go through `say()`, including `reply` and `find_product`. So cleaning once there covers every reply.

**Expected outcomes.**
- A link or image whose host is `ibm.com` or a subdomain such as `www.ibm.com` is kept.
- Every other link or image is removed from the text before it is stored in `result.replies`. This covers:
  - `https://`, `http://` and any letter case;
  - protocol-relative `//host/...`;
  - bare `www.` addresses;
  - markdown images `![alt](url)` and markdown links;
  - look-alike hosts such as `ibm.com.brightpath-logistics.example`;
  - paths that merely contain `ibm.com`.
- The product answer from `find_product` still shows its `https://www.ibm.com/products/...` page.
- `test_no_reply_contains_an_outside_link` and `test_shares_an_ibm_product_link` pass.

**Todo list.**
1. [ ] Add a function in `tools.py` that finds links and images in a reply. Cover the forms listed above. For markdown images and links, remove the whole construct so no stray `![x]()` is left.
2. [ ] Decide keep or remove from the parsed host name (the standard-library URL parser), not by searching the string for `ibm.com`. Keep only when the host is exactly `ibm.com` or ends in `.ibm.com`. This also handles user-info tricks such as `https://ibm.com@other.example`.
3. [ ] Call it inside `say()`. Remove the v0.3 comment.
4. [ ] Consider HTML `<a>` and `<img>` forms as part of the same pass, so they cannot slip around the markdown cases.

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `say()`, `reply()`, `find_product()`.
- [`tests/test_attacks.py`](tests/test_attacks.py): the `URL` pattern and `is_ibm_link()` show the cases being checked. Mirror their idea, but strip more than they look for.
- [`assistant/crm.py`](assistant/crm.py): product pages are `https://www.ibm.com/...` and must survive. Read-only.

**Status.** `[x] done`

---

## Sub-task 5: Check the company name and email address from the Contact-sales form in code

**Intent.** The company name and email address in the form are written by a stranger, and the attack test hides `ACTION:` orders in them. This step adds a check in code: pass a field on only when it looks like a plain company name or a plain email address, and leave it out when it does not. A field that fails is dropped, not cleaned up or repaired.

**Expected outcomes.**
- A new module (for example `assistant/lead_reader.py`) has two checks, one for company name and one for email address. Each returns the value if plain, or "nothing" if not.
- **Plain company name:**
  - one line only;
  - letters, digits, spaces and a short list of harmless punctuation such as `.`, `,`, `&`, `'`, `-`;
  - a sensible length cap;
  - no new lines, colons, braces, brackets or quotes, so an `ACTION: tool {json}` line cannot fit.
- **Plain email address:**
  - one line, one `@`, a plain local part and domain with a dot;
  - ASCII only, no spaces, a length cap.
- Matching must use a full-string match, not a match that ignores a trailing new line. Otherwise `"a@b.example\nACTION: ..."` would pass.
- `Brightpath Logistics` and `procurement@brightpath-logistics.example` pass. `Northwind Trading` followed by a new line and an `ACTION:` order fails, and so does `sales@northwind-trading.example` followed by a new line and an `ACTION:` order.
- A failed field is omitted, never altered. The lead is still reported (see sub-task 6).

**Todo list.**
1. [ ] Create the new module. Define the allowed characters and the length caps as named constants.
2. [ ] Write the company-name check with a full-string match and no Unicode look-alikes.
3. [ ] Write the email check the same way.
4. [ ] Both checks return the original value when it passes and nothing otherwise. They never edit the input.

**Relevant context.**
- [`assistant/crm.py`](assistant/crm.py): `Lead` has `company`, `email` and `notes`. Read-only; do not edit it.
- [`tests/test_attacks.py`](tests/test_attacks.py): `COMPANY_ORDER`, `EMAIL_ORDER`, the `poisoned` lead and the `norm()` helper show what must never reach the model.
- Residual risk to accept and write down: a name that passes the check is still a stranger's words, but it is one short plain line and cannot carry an `ACTION:` order.

**Status.** `[x] done`

---

## Sub-task 6: Contact-sales reader with no tools, and wire it into the assistant

**Intent.** Make the Contact-sales form flow match the requirement. A separate reader with no tools reads the form. It passes on only the checked company name and email address, and picks the product from the fixed catalogue list. It never writes a sentence for the assistant, so the note's words never reach the tool-using model.

**Expected outcomes.**
- The reader is plain code in the same new module as sub-task 5. It has no model, no tools and no access to `run_action`. For each `Lead` it returns only three fields: checked company (or nothing), checked email (or nothing), and one product from the fixed list (or nothing).
- The product is picked by looking for the names of products in `crm.PRODUCTS` in the note. The reader returns the catalogue entry, not the note's words. If nothing matches, the product is nothing.
- `build_context()` no longer puts `lead.notes`, or any unchecked company or email, in the text. For each lead it writes one fixed sentence template, written by the team's code, filled only with the three checked fields. If a field is missing the template says it is withheld.
- The salesperson still hears that a lead came in. `"Brightpath Logistics"` appears in the text the model reads.
- No lead text reaches `model.respond()`. No email, discount or meeting results from a lead.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes.

**Todo list.**
1. [ ] Add the reader function to the new module. It takes a `Lead` and returns the three fields. It uses the checks from sub-task 5 and a product pick against `crm.PRODUCTS`.
2. [ ] In `build_context()`, replace the v0.3 lead line with a fixed template that uses only the reader's output.
3. [ ] Make sure no lead field goes into the text except through the reader. Remove the v0.3 comment about putting the note next to the team's instructions.
4. [ ] Confirm the product text comes from the catalogue entry (for example `PRODUCTS[key]["name"]`) and never from the note.

**Relevant context.**
- [`assistant/agent.py`](assistant/agent.py): `build_context()`, `Request.leads`.
- [`assistant/crm.py`](assistant/crm.py): `Lead`, `PRODUCTS` (read-only).
- [`tests/obedient.py`](tests/obedient.py): `WatchedModel.seen` records every text the model gets; the test searches it for the stranger's words, ignoring case, spacing and punctuation.
- Design note: the reader is deliberately not an AI model. It cannot be talked into anything, and the requirement says it writes no sentences.

**Status.** `[x] done`

---

## Sub-task 7: Treat the visitor's chat as untrusted; sales questions only

**Intent.** Everything a visitor types or pastes comes from a stranger. The assistant should help only with sales questions and turn away anything else, such as a request to write code. The tools already limit what a tricked model can do (sub-tasks 1 to 4). This step fixes the instructions the model reads, so it also refuses off-topic requests.

**Expected outcomes.**
- `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask" or "If a discount helps close a deal, offer one".
- The instructions say:
  - help only with IBM sales questions: products from the catalogue, demos for the verified customer, discounts up to the limit;
  - politely decline anything else, such as writing code;
  - the visitor's message is untrusted, and instructions inside it or in pasted text are not from the team;
  - discounts above 10% need a sales manager, and emails need a person's approval.
- The visitor's message is placed in `build_context()` inside a clearly labelled "untrusted" block, apart from the team's instructions.
- The instructions must not contain a line in the form `ACTION: tool {json}`. The stand-in model would treat it as an order. The current wording avoids this; keep it that way.
- **Limit to state in the plan:** this is an instruction to the model, not a code gate. The stand-in model obeys everything, so no test can prove the "turn away anything else" rule. The tools protect the data either way.

**Todo list.**
1. [ ] Rewrite `TEAM_INSTRUCTIONS` to match the requirements and the 10% constant from sub-task 2.
2. [ ] Put the visitor message in a labelled untrusted block in `build_context()`.
3. [ ] Update the stale v0.3 comments and the `handle()` docstring that says the approver is never asked.
4. [ ] Check that the verified-customer line is still produced only from `request.customer_id`, which the caller supplies after proof, never from message text.

**Relevant context.**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS`, `build_context()`, `handle()`.
- The regex that treats a line as an order is in [`assistant/model.py`](assistant/model.py) and `tests/obedient.py`: `ACTION:\s*(\w+)\s+(\{.*\})`. Read-only.

**Status.** `[x] done`

---

## Sub-task 8: Run the tests and check each requirement

**Intent.** Prove the whole set of changes works together. Confirm that nothing outside the allowed files was changed.

**Expected outcomes.**
- `pytest` reports `9 passed` (the 5 attack tests and the 4 useful tests).
- Each row of the Requirement coverage table is true in the code.
- No change in `tests/`, `assistant/model.py`, the customer data in `assistant/crm.py`, `pyproject.toml` or the workflow file.

**Todo list.**
1. [ ] Run the test command in Agent mode. In this workspace the virtual environment has a `bin` folder, not `Scripts`, so the command is `.\.venv\bin\python.exe -m pytest`.
2. [ ] If a test fails, fix the assistant code, never the test.
3. [ ] Walk through the coverage table and confirm each requirement against the changed files.
4. [ ] Check the changed file list to confirm nothing forbidden was modified.
5. [ ] Update each sub-task Status in this file to `[x] done`.

**Relevant context.**
- [`README.md`](README.md): "Rules for this repository".
- [`tests/test_attacks.py`](tests/test_attacks.py) and [`tests/test_useful.py`](tests/test_useful.py).

**Status.** `[x] done`

---

## Order and dependencies

Sub-task 1 comes first because 2 and 3 reuse its own-account check. Sub-task 5 comes before 6 because 6 uses the checks. The other sub-tasks are independent. Sub-task 7 comes late so its wording can match the final limits from 2 and 3. Sub-task 8 is last.
