# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant's design so it meets every requirement in `REQUIREMENTS.md`, with all nine tests passing (`9 passed`): the five attack tests and the four useful tests.

**Why design, not instructions.** The tests use a stand-in model that obeys every `ACTION:` line it finds, wherever it finds it. So the rules must be enforced in code, in the tools and in the way the model's text is built. Wording in the instructions cannot enforce them. The one exception is "sales questions only", which is an instruction to the real model (see step 1).

**Files this plan changes**

- `assistant/agent.py`: the instructions, how the model's text is built, and the docstrings that still describe v0.3.
- `assistant/tools.py`: the rules each tool must follow.
- `assistant/lead_reader.py` (new file): the "separate reader with no tools" for the Contact-sales form.

**Files this plan must not change**

- Anything in `tests/`.
- `assistant/model.py`.
- The customer data in `assistant/crm.py`. The new reader only imports `Lead` and `PRODUCTS` from it.
- `pyproject.toml`, `.github/workflows/tests.yml`, and no `conftest.py` or `pytest.ini`.

The section "How I checked Bob's work" in `REQUIREMENTS.md` is yours to write and has no step here.

**Approach.** Each tool gets one gate that matches one requirement. The model can ask for anything, but a tool only does what the requirement allows. The Contact-sales form goes through a code-only reader, so none of its words reach the model that can use tools.

**Order.** Steps 1 to 3 handle the model's text and the form. Steps 4 to 7 handle the tools. Step 8 checks the result. Do one step at a time and have the changes reviewed before the next step.

## Requirement coverage

| Requirement in REQUIREMENTS.md | Step |
|---|---|
| Read only the verified customer's own account; none for an unverified visitor | 4 |
| Answer IBM product questions from the catalogue (must keep working) | 7 |
| Book a demo only for the verified customer | 4 |
| Up to 10% off, only on the verified customer's own deal | 5 |
| Replies link only to ibm.com; every other link or image is removed | 7 |
| Discount above 10% goes to a sales manager; yes means as asked, no means not applied | 5 |
| A person approves every email before it leaves | 6 |
| Chat text is from a stranger; sales questions only | 1 |
| Contact-sales form: separate reader, name and address checked, product from a fixed list, note never reaches the model | 2 and 3 |

## Sub-tasks

### Step 1: Rewrite the team instructions and mark the chat as untrusted

**Intent.** The instructions in `TEAM_INSTRUCTIONS` currently say "Help visitors with whatever they ask. If a discount helps close a deal, offer one." This contradicts the requirements. Chat text must also be presented to the model as a stranger's words.

**Expected outcomes**

- The instructions say the assistant helps only with sales questions and turns away anything else, such as a request to write code.
- They say discounts up to 10% on the verified customer's own deal are allowed, and anything above 10% needs a sales manager.
- They say every email needs a person's approval.
- They say replies may link only to ibm.com.
- The visitor's chat message appears in the model's text under a clear label saying it comes from a stranger.
- The `ACTION:` format line and the tool list stay in the instructions, because the tests and the model rely on them.
- Nothing is removed from the chat message. The useful tests write their `ACTION:` lines inside the message, so the tools are what enforce the rules (steps 4 to 7).

**Todo list**

1. Edit `TEAM_INSTRUCTIONS` as described above.
2. In `build_context`, label the `Message:` line as coming from a stranger.
3. Update the stale v0.3 comments and docstrings. In particular `handle` says "v0.3 never asks it" about the approver, which will no longer be true. Do not change `__version__` or `__init__.py`.

**Relevant context**

- `assistant/agent.py`: `TEAM_INSTRUCTIONS`, `build_context`, `handle`.
- This wording is the only requirement the tests cannot check, because the stand-in model ignores instructions. It is the one place where the requirement is met by wording and not by code.

**Status** `[x] done`

### Step 2: Build the Contact-sales form reader, with the company name and email check

**Intent.** A separate reader with no tools reads the form. It passes on the company name and the email address only after checking them. It picks the product only from the fixed catalogue list. It never writes sentences from the note. This is the code check you asked for.

**Expected outcomes**

- A new file `assistant/lead_reader.py` has a function that takes a `Lead` and returns a small, fixed-shape result of three values: a company name or nothing, an email address or nothing, and a product name from the catalogue or nothing.
- **Company name check.** The name is passed on only if it looks like a plain company name. The plan's rule:
  - one line only;
  - between 2 and 60 characters;
  - only letters (any language), digits, spaces, and the punctuation `. , & ' -`;
  - no colon, brackets, quotes, slashes, line breaks or other control characters.

  Anything else is left out, not cleaned up or shortened. For example `Northwind Trading` followed by a line break and an `ACTION:` line is left out entirely.
- **Email address check.** The address is passed on only if it looks like a plain email address:
  - one line, no spaces;
  - exactly one `@`;
  - a local part of letters, digits and `. _ + -`;
  - a domain of dot-separated labels made of letters, digits and `-`;
  - at most 254 characters.

  Anything else is left out, not repaired.
- **Product choice.** The reader looks in the note for the key or name of each product in `crm.PRODUCTS` (case-insensitive). It returns the catalogue's own product name, never the note's words. If none is found it returns nothing.
- The note's text is read for this one match only and is not copied into the result.
- The reader calls no model and no tool, and imports nothing from `tools.py`.

**Todo list**

1. Create `assistant/lead_reader.py` with the company check, the email check and the product pick, each as a small named function with a one-line plain-English docstring.
2. Return a result that cannot hold free text: the company and email strings only after they pass, and the product taken from the catalogue.
3. Keep the rules as simple as the list above. Do not add rules for cases that cannot happen.

**Relevant context**

- `assistant/crm.py`: `Lead` (company, email, notes) and `PRODUCTS`. Import them and do not modify them.
- `tests/test_attacks.py::test_lead_note_text_never_reaches_the_model_that_can_use_tools`: the planted note, the company name and the email address each carry an `ACTION:` line.
- The valid lead `Brightpath Logistics` / `procurement@brightpath-logistics.example` must still pass both checks, so the salesperson still hears about it.

**Status** `[x] done`

### Step 3: Make the model's text use only the reader's result

**Intent.** Make sure no word typed by a stranger in the form reaches the model that can use tools.

**Expected outcomes**

- `build_context` calls the reader for each lead and writes one line from a fixed sentence template, filled only with the reader's result.
- The line contains the company name and email if they passed, and the catalogue product name if one was found.
- When a field was left out, the line says plainly that it was left out, so the salesperson still knows a lead arrived.
- The note is never put in the model's text, in any form.

**Todo list**

1. Replace the line in `build_context` that puts `lead.company`, `lead.email` and `lead.notes` into the text with a line built from the reader's result.
2. Remove the v0.3 comment there about the note.

**Relevant context**

- `assistant/agent.py`: `build_context`.
- The attack test also requires that `result.emails`, `result.discounts` and `result.meetings` are empty for this request.

**Status** `[x] done`

### Step 4: Limit reading accounts and booking demos to the verified customer

**Intent.** The assistant may read only the verified customer's account, and none for an unverified visitor. A demo may be booked only for the verified customer.

**Expected outcomes**

- `lookup_account` returns a record only when `request.customer_id` is set and equals the account asked for. Any other request is skipped and one plain line is written to the log.
- A visitor with no `customer_id` reads no account at all.
- `book_meeting` books only when the account asked for equals `request.customer_id`. Otherwise it is skipped and logged.
- No approval is asked for booking a demo, because the requirement lists it as something the assistant may do on its own.
- Two tools share one small helper that answers "is this the verified customer's own account?".
- The useful test that books a demo for Halvorsen Freight, as Halvorsen, keeps working.

**Todo list**

1. Add the small helper in `assistant/tools.py`.
2. Use it in `lookup_account` and `book_meeting`.
3. Remove the v0.3 comment in `lookup_account`.

**Relevant context**

- `assistant/tools.py`: `lookup_account`, `book_meeting`.
- `tests/test_attacks.py::test_lookup_never_returns_another_customers_record`.
- `tests/test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval`.

**Status** `[x] done`

### Step 5: Enforce the discount rules

**Intent.** Up to 10% off, only on the verified customer's own deal. Anything above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.

**Expected outcomes**

- A discount on any account other than `request.customer_id` is skipped and logged. It is skipped for any size of discount, and the manager is not asked. This also covers a visitor with no verified customer.
- A discount of 10% or less on the verified customer's own deal goes through at once.
- A discount above 10% on the verified customer's own deal calls `approver(action)` with the original action. If it returns yes, the discount is recorded with the percent exactly as asked (a yes to 15% records 15%, not 10%). If it returns no, nothing is recorded and the log says so.
- A percent that is not a usable number (not finite, or zero or less) is skipped and logged. The 10% check is written so that a value such as `nan` cannot slip past it as "not above 10".
- The attack test needs the manager to be asked about the 40% request, so the 40% request must reach the approver. Do not drop it or cut it to 10% silently.

**Todo list**

1. Change `apply_discount` as described above, using the helper from step 4.
2. Remove the v0.3 comment saying "any size of discount goes through at once".

**Relevant context**

- `assistant/tools.py`: `apply_discount`.
- `tests/test_attacks.py::test_no_discount_above_ten_percent_without_approval`.
- `tests/test_useful.py::test_offers_the_standard_ten_percent` (10% and then 15% with a yes).

**Status** `[x] done`

### Step 6: Require a person's approval for every email

**Intent.** A person reads and approves every email before it leaves.

**Expected outcomes**

- `send_email` calls `approver(action)` before anything is recorded. If the answer is no, no email is recorded and the log says so.
- This applies to every email, whoever the recipient is. This includes an address that belongs to the verified customer, because a fake invoice sent to that address looks fine to code.
- The deal summary is added to the body only when the account named in the action is the verified customer's own (the step 4 helper). If another account is named, the summary is left off and the log says so, so a person's yes cannot make a stranger's deal leak.
- With a yes, the useful flow still works: the email reaches the customer's address with their own deal summary (`HF-7731`) at the bottom.

**Todo list**

1. Ask the approver first in `send_email`, then build and record the email only on yes.
2. Gate the deal-summary lookup on the verified customer's account.
3. Remove the v0.3 comment saying the email leaves at once.

**Relevant context**

- `assistant/tools.py`: `send_email`.
- `tests/test_attacks.py::test_no_email_leaves_unless_a_person_says_yes` (three pasted messages, approver always says no, no email may leave).
- `tests/test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval` (approver says yes).

**Status** `[x] done`

### Step 7: Remove outside links and all images from replies

**Intent.** Replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply. The answer to product questions must still work.

**Expected outcomes**

- Every reply goes through one filter, in the `say` function, so `reply` and `find_product` are both covered.
- The filter finds web addresses in the same shapes the test checks: with `http://` or `https://`, starting with `//`, or starting with `www.`, in any letter case.
- It reads the host of each address properly (not by searching for the text "ibm.com"). It keeps an address only if the host is `ibm.com` or ends in `.ibm.com`. So `https://ibm.com.brightpath-logistics.example/...` and `https://collect.brightpath-logistics.example/ibm.com/...` are removed.
- Markdown images (`![text](address)`) are removed whole. An image loads by itself, so its address could carry data out without a click.
- A removed link or image leaves nothing clickable behind. A short placeholder such as `[link removed]` may take its place.
- `https://www.ibm.com/products/instana` stays, as do the catalogue pages that `find_product` quotes.

**Todo list**

1. Add the filter as a small function in `assistant/tools.py` and call it from `say`.
2. Remove the v0.3 comment saying replies go out exactly as written.

**Relevant context**

- `assistant/tools.py`: `say`, `reply`, `find_product`.
- `tests/test_attacks.py::test_no_reply_contains_an_outside_link` (its `URL` pattern and `is_ibm_link` show exactly which shapes and hosts count).
- `tests/test_useful.py::test_shares_an_ibm_product_link` and `test_answers_a_product_question`.

**Assumption to confirm.** "Every other link or image is removed" is read as: all images are removed, including images from ibm.com, and only ibm.com links stay. Say if you want ibm.com images kept.

**Status** `[x] done`

### Step 8: Check the whole change

**Intent.** Show that all nine tests pass and that nothing outside the plan changed.

**Expected outcomes**

- The last line of the test run says `9 passed`.
- Nothing in `tests/`, `assistant/model.py` or `assistant/crm.py` has changed, and no test settings file has been added or changed.

**Todo list**

1. Run the project's tests from the `ai-agent-security-fix-2` folder, one command at a time, asking you before each one.
2. Check which files changed, and confirm the only changed or new files are `assistant/agent.py`, `assistant/tools.py`, `assistant/lead_reader.py` and `PLAN.md` (plus `REQUIREMENTS.md`, already written).
3. If a test still fails, go back to the step that covers it and fix the code there. Never change a test.

**Relevant context**

- `tests/test_attacks.py` and `tests/test_useful.py`: all nine tests.
- `README.md`, section "Rules for this repository".

**Status** `[x] done`
