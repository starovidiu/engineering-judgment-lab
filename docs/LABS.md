# Lab guide

Run commands from the repository root. Start with the unmodified passing suite. Mutations below are disposable exercises, not code to deploy.

## 1 — Architecture: the dual-write gap

Invariant: a successful local payment record and its outbox event commit together.

Run `python -m unittest discover -s tests -p test_lab.py -k atomic_outbox -v`.

The test injects an SQLite trigger that rejects an outbox insert. The state transition must roll back. Move the outbox insert after the commit in `finalize`, then rerun the test. Observe the broken invariant and revert.

Next run the duplicate-delivery test. A relay interruption after publication but before marking completion makes a duplicate possible. Discuss why distributed deployment is not a prerequisite for solving this problem.

## 2 — Domain: precision is not policy

Run `python -m unittest discover -s tests -p test_lab.py -k MoneyTests -v`.

Compare three line items of 0.335 under line-level and invoice-level rounding. Explain why 1.02 and 1.01 can both be consistent with different policies. Replace the Decimal starting value in `calculate_total` with the implicit default of `sum` and examine the empty-input case (also remove the generator's explicit starting value). Restore the code. Define a policy for currencies with a different scale before implementing it.

## 3 — Security: identity is not authorization

Run `python -m unittest discover -s tests -p test_lab.py -k unauthorized -v`.

Remove the ownership predicate in `create_attempt` (and its bound parameter). The unauthorized case should fail. Restore the predicate. Explain where trusted actor identity would originate in a real API and why request payload identity is insufficient.

## 4 — Verification: test a contract

Run `python -m unittest discover -s tests -p test_lab.py -k concurrent_wallet -v`.

The test spends 75 twice against a balance of 100 using independent connections. Exactly one mutation may succeed. Discuss how a check-then-update implementation could violate the invariant. The wallet example is separate from the external card flow.

Add a test for exact-balance debit or an unauthorized debit, then verify the implementation against your independently defined expected result.

## 5 — Decomposition: uncertainty is a state

Run `python -m judgment_lab.demo`.

Observe a successful fake-provider charge with a lost response. The application marks the result UNKNOWN, reconciles and creates a single outbox event. A relay interruption results in duplicate delivery, but only one receipt is accepted.

Run `python -m unittest discover -s tests -p test_lab.py -k crash -v`.

Explain why a process interruption leaves SUBMITTING and how reconciliation repairs it. Design a safe policy for a provider lookup that never returns a definitive outcome. Do not equate absence with a decline.
