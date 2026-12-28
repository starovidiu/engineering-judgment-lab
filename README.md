# Engineering Judgment Lab

**Code is cheaper. Judgment is not.**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![CI](https://github.com/starovidiu/engineering-judgment-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/starovidiu/engineering-judgment-lab/actions/workflows/ci.yml)
[![Read on Medium](https://img.shields.io/badge/Medium-Read%20the%20article-black?logo=medium)](https://medium.com/@tmucb.all/the-most-valuable-developers-in-2027-wont-be-the-fastest-coders-2f328e948282)

Five executable Python labs exploring architecture, domain invariants, security, verification and failure recovery through a simulated payment system.

## Companion article

**[The Most Valuable Developers in 2027 Won’t Be the Fastest Coders](https://medium.com/@tmucb.all/the-most-valuable-developers-in-2027-wont-be-the-fastest-coders-2f328e948282)** — by Ovidiu Dumitru.

The article explains why engineering judgment becomes more valuable as AI accelerates code generation. This repository turns its five core skills into reproducible experiments with failure scenarios and regression tests.

AI can generate implementations. Engineers remain responsible for architecture, business invariants, authorization, evidence and recovery.

## Quick start

Requires Python 3.11 or newer. No third-party dependencies, API keys, Docker or real payment services.

```bash
git clone https://github.com/starovidiu/engineering-judgment-lab.git
cd engineering-judgment-lab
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
| Architecture | [`store.py`](judgment_lab/store.py) | Database commit succeeds, message publication fails |
| Domain knowledge | [`money.py`](judgment_lab/money.py) | Rounding policy changes invoice totals |
| Security | [`store.py`](judgment_lab/store.py) | Authenticated actor attempts to access another account |
| Verification | [`test_lab.py`](tests/test_lab.py) | Two concurrent debits overspend a wallet |
| Decomposition | [`gateway.py`](judgment_lab/gateway.py) | Provider charges successfully but response is lost |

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

**Ovidiu Dumitru**

- [Read the companion article on Medium](https://medium.com/@tmucb.all/the-most-valuable-developers-in-2027-wont-be-the-fastest-coders-2f328e948282)
- [Medium profile](https://medium.com/@tmucb.all)
- [Portfolio](https://ovidiu.dumitru.skilled.ro/)

## License

See the repository’s [LICENSE](LICENSE) file for the applicable license terms.
