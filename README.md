# Engineering Judgment Lab

**Code is cheaper. Judgment is not.**


A practical companion to *The Most Valuable Developers in 2027 Won’t Be the Fastest Coders*, by Ovidiu Dumitru. The article URL will be added after publication.

AI can generate implementations. Engineers remain responsible for architecture, business invariants, authorization, evidence and recovery.

## Quick start

Requires Python 3.11 or newer. No third-party dependencies, API keys, Docker or real payment services.

```bash
python -m judgment_lab.demo
python -m unittest discover -s tests -v
```

Expected demo output:

```text
After lost response: UNKNOWN
After reconciliation: SUCCEEDED
Provider charges: 1
Event: payment.succeeded:attempt-1 new receipt: True
Simulated crash after publish
Event: payment.succeeded:attempt-1 new receipt: False
```

## Five engineering labs

| Lab | Code | Failure to investigate |
| --- | --- | --- |
| Architecture | `store.py` | Database commit succeeds, message publication fails |
| Domain knowledge | `money.py` | Rounding policy changes invoice totals |
| Security | `store.py` | Authenticated actor attempts to access another account |
| Verification | `tests/test_lab.py` | Two concurrent debits overspend a wallet |
| Decomposition | `gateway.py` | Provider charges successfully but response is lost |

Read [the lab guide](docs/LABS.md) and [the design boundaries](docs/DESIGN.md) before modifying the examples.

## The payment workflow

```mermaid
flowchart TD
  A[Authorized payment attempt] --> B[Persist CREATED]
  B --> C[Claim SUBMITTING]
  C --> D[Fake provider with stable key]
  D -->|Response received| E[Atomic success and outbox write]
  D -->|Response lost| F[UNKNOWN]
  D -->|Process interrupted| G[SUBMITTING remains]
  F --> H[Reconcile by attempt key]
  G --> H
  H -->|Found| E
  H -->|Not found| I[Remain uncertain]
  E --> J[Outbox relay]
  J --> K[Deduplicated receipt]
```

## What the tests establish

The regression suite exercises rounding, empty inputs, non-finite numbers, invalid amounts, authorization, parameter conflicts, lost responses, interrupted state transitions, atomic rollback, duplicate delivery, concurrent fake-provider requests and concurrent SQLite wallet debits.

Tests provide evidence for these specific invariants, not certification of an entire payment system.

## AI-assisted exercise

Ask a coding assistant to implement one lab from its business invariant alone. Before accepting its code, independently write a failing test for a failure case. Compare the implementation against the invariant rather than against the reference implementation's formatting.

Use [the review checklist](docs/REVIEW.md) to record evidence and trade-offs.

## Limitations

Educational code only. The fake provider is in-memory and its idempotency records do not expire. Simulated application interruptions preserve the fake provider instance. SQLite is used to demonstrate local transaction behavior, not distributed consistency. Authentication, real webhooks, provider-specific retention, refunds, settlement, currency validation and production operations are out of scope. The outbox relay assumes one worker; receipt deduplication demonstrates a local record, not exactly-once external delivery. The FAILED state is reserved for an extension exercise; no live provider decline protocol is modeled.

## Author and article

Ovidiu Dumitru — [Medium](https://medium.com/@tmucb.all) · [Portfolio](https://ovidiu.dumitru.skilled.ro/)

## License

No redistribution license is granted in this draft package. The repository owner should select a license before public release; see `LICENSE-NOTE.md`.
