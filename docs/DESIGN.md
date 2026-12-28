# Design decisions and boundaries

## ADR 001 — Modular application before distributed services

Status: accepted for this lab. Use Python modules and SQLite rather than independently deployed services. Benefits: reproducibility and explicit transaction boundaries. Trade-off: no distributed deployment demonstration. Revisit when independent scaling or ownership is a concrete requirement.

## ADR 002 — Monetary representation

External card attempts use positive integer minor units. A separate Decimal exercise illustrates a two-decimal invoice-level HALF_UP policy; it is not universal. Inputs are bounded only by practical runtime limits, not production validation. A real integration must validate currency, scale, magnitude and provider rules.

## ADR 003 — Provider uncertainty

Persist the attempt before calling the provider, use the same key for the same immutable payload, and refuse blind resubmission of uncertain attempts. Reconciliation resolves observed success. No definitive decline is simulated. A production system requires provider-specific lookup, expiry, retry and escalation policies. The fake provider is an in-memory model, not durable remote storage.

## ADR 004 — Outbox delivery

Commit success and event atomically, publish separately, and tolerate duplicates. Receipt deduplication alone does not provide exactly-once email or other external effects. For a local consumer mutation, put the receipt and mutation in one transaction.

## Threat and failure boundaries

The caller of create_attempt must supply a server-authenticated actor; the lab does not implement authentication. Internal submit, reconcile and finalize functions are trusted worker interfaces, not public endpoints. SQLite write serialization protects the illustrated local debit. No authorization revocation policy, multi-tenant deployment, worker lease, webhook signature verification, distributed broker or real payment credentials are provided.
