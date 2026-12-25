# Implementation and verification plan

The release target is reproducible recovery of order balances after worker
crashes. The current checkout contains generators for customers and products,
a relational schema and a disposable PostgreSQL check. All milestones below
are planned. Each should end with an executable test and a review of its
output before the next change.

| Milestone | Work | Evidence of completion |
| --- | --- | --- |
| 1. Synthetic commerce | Extend the seeded generator with orders, lines, taxes, shipping, split captures and partial refunds. | Regenerating a seed yields the same events. Valid invoices satisfy the schema and malformed fixtures fail. |
| 2. Arithmetic | Implement deterministic discount allocation and partial reversals in cents. | Enumerate small carts and compare line sums, invoice totals and remaining refundable amounts with hand-calculated cases. |
| 3. Reference model | Build an independent batch calculation from raw input files. | The [worked order](blueprint.md) produces 10,299 net cents. Two same-value payments with distinct IDs both survive. |
| 4. Event log | Ingest local CSV and JSONL deliveries, retain source positions and detect retries and conflicts. | A retry changes no money. A conflicting identity remains traceable. Missing positions block checkpoint advancement. |
| 5. Incremental processing | Apply affected-order changes and commit the source checkpoint atomically. | Every committed prefix matches its batch reference after restart. |
| 6. Late corrections | Resolve pending refunds, late captures and historical changes. | Reordering a fixed set of valid events yields identical canonical balances and corrected daily totals. |
| 7. Crash simulation | Build a seeded supervisor that interrupts a separate worker at named transaction boundaries. | A saved seed and list of actions reproduce the same interruptions and recovery sequence. |
| 8. Failure reduction | Remove irrelevant events and crashes while retaining the same discrepancy and required references. | A deliberately faulty test reducer yields a smaller replayable failure. Removing any one remaining independent action loses that failure. |
| 9. Scale and verification | Compare incremental output and an independent rebuild on bounded batches. | Both acceptance runs below pass with zero unexplained differences. |
| 10. Investigation | Expose differences, unresolved events and replay histories through local SQL reports and an optional Streamlit view. | Trace a mismatched daily total to the source events and reproduce it from the stored schedule. |

## Acceptance runs

These targets will be tested against locally generated synthetic data.
Record the code revision, input seed, batch size, row counts, elapsed time,
peak memory use and restart count for each run.

### A. Small cases with many failure schedules

Run 2,000 deterministic schedules on small streams. Include duplicate
deliveries, missing dependencies, late events, conflicting IDs and reordered
inputs. Interrupt the worker before a write, after balance writes, after the
checkpoint update but before commit, and after commit but before acknowledgement.
Use explicit barriers between the supervisor and worker so that a schedule can
be replayed without depending on wall-clock timing.

After recovery, compare each durable prefix with the reference for that prefix.
Then drain all inputs and compare the final business rows. Preserve the seed,
input subset, crash positions and first divergent row for any failure. A
reduced schedule must reproduce the same discrepancy.

### B. Large replay

Generate 300,000 orders, two captures per order and one partial refund per
order. This gives 1,200,000 distinct events before adding 120,000 duplicate
deliveries. Reorder a subset so that some refunds arrive before their
captures. Inject 100 worker exits across the four boundaries, with 25 at
each. Use a single full-size run with bounded batches and a separate rebuild.

Require all 1,200,000 valid identities to be accounted for, no duplicate
financial effects, zero unresolved valid refunds after drain and zero row or
cent discrepancies. Replaying all deliveries a second time must leave business
results unchanged. Measure resource use against a four-core, 16 GB machine.
