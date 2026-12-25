# Incremental reconciliation design

**Status** — proposed. The current [schema](../source_systems/commerce_db/init/001_create_schema.sql)
and [loader](../generator/load_commerce.py) provide the starting data.
The event log, processor, simulator and reference calculation below are future work.

## A case the engine must resolve

An order has €100.00 of goods, a €10.00 discount, €18.00 tax and €5.00
shipping. The invoice total is €113.00. Two captures settle it. A refund
against the second capture reaches the importer first.

| Delivery | Event | Expected behavior |
| --- | --- | --- |
| 1 | Order O at €113.00 | Open a balance of €113.00. |
| 2 | Capture A of €65.00 | Leave €48.00 outstanding. |
| 3 | Refund R of €10.01 against missing B | Record R as pending. Do not book a refund yet. |
| 4 | Retransmission of A with the same ID | Advance the input cursor without another credit. |
| 5 | Capture B of €48.00 | Settle the invoice and apply the pending refund once. |
| 6 | Retry delivery 5 after a lost acknowledgement | Leave every monetary balance unchanged. |

After recovery the ledger should show €113.00 captured, €10.01 refunded and
€102.99 net collected. The original invoice remains €113.00. Net cash
collected is distinct from recognized accounting revenue. A separate case
with two €56.50 captures carrying different IDs must keep both payments.

## What the engine owns

The engine will use Python and SQL on one local PostgreSQL instance.
PostgreSQL provides durable transactions. The Python code defines event
identity, ordering, replay, correction and checkpoint rules.

1. **Receive.** Persist each delivery at a monotonically increasing position
   in a local source stream. Retain its business ID, event type, order ID,
   occurrence time, parent reference and exact amounts. An input position
   identifies a delivery. A stable pair of source and event ID identifies a
   business event across repeated deliveries.
2. **Validate.** A repeat ID and identical canonical payload is a retry.
   A repeat ID with different content is a conflict. Retain a diagnostic
   and exclude the disputed event from settlement until it is resolved.
   Recompute affected orders if a previously accepted event becomes disputed.
3. **Project.** Recalculate only affected orders from accepted events.
   Resolve parent references before dependents and use occurrence time,
   source and ID to break ties deterministically. Keep unresolved references
   visible. For a late event, replace the affected order's contributions to
   the original reporting dates and adjust those daily totals by the difference.
4. **Commit.** A single writer locks the source checkpoint. In one transaction
   it saves deduplication decisions, pending references, order balances, daily
   adjustments and the highest contiguous processed position. A missing
   position stops advancement. A pending refund is safe to checkpoint only
   when its unresolved dependency is durable.
5. **Resume.** Acknowledge the batch after commit. On restart read the
   durable position for each source and resume there. Replayed deliveries
   may occur repeatedly. Each accepted payment or refund must contribute
   exactly once to the final result.

The initial scope is one writer, local inputs and one database. It covers
worker crashes and duplicate delivery. Loss of the database itself and
atomic commits across external services are out of scope.

## Cent-level rules

Use integer EUR cents for ledger operations. Validate decimal input before
conversion. Keep the existing invoice equation
`subtotal - discount + tax + shipping = total`. Every amount must reconcile
both at the order level and across the allocated line items.

For an invoice discount, allocate proportional shares using whole cents.
Assign leftover cents by descending fractional remainder with line ID as a
stable tie-breaker. For example, split one cent across three equal lines by
assigning it to the first line in ID order. Reversals use the original
allocations. Cumulative refunds cannot exceed their captured amount.
Reject an invalid amount with a recorded reason instead of silently clamping it.

## Independent comparison

Build a separate batch reference that reads the immutable inputs, groups
business identities, resolves dependencies and recomputes expected results
from scratch. It must not import the incremental reducer or use checkpoints,
current projections or previously computed aggregates. Start with hand-checked
fixtures such as the order above so that agreement alone cannot hide a shared
misinterpretation.

Compare sorted business rows in both directions, including invoice amounts,
captures, refunds, net amounts, pending references, conflict IDs and per-day
totals. Exclude run-specific timestamps and delivery counters. Separately
verify that each checkpoint covers precisely its committed prefix. A single
missing key, unexpected row or one-cent difference fails the run.
