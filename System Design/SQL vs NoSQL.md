# SQL vs NoSQL

[[PostgreSQL]] · [[DynamoDB]]

> [!tip] How to pick a database in 30 seconds
> Name the **two busiest queries** and **one rule that must never break**. Show the key or index for each query, how concurrent writes preserve the rule, and what you'll do when one key gets hot.

**Default to Postgres** for a product with relationships, evolving queries and multi-row updates. **Choose DynamoDB** when you can name the keys up front, traffic spreads across them and you want managed horizontal scaling. Either can handle a large dataset. Explain the workload that tips the decision.

## 1. What changes in the design?

SQL is a query language. In interviews, “SQL vs NoSQL” usually compares relational databases with several other data models. This table uses two concrete systems.

| Question | PostgreSQL | DynamoDB |
|---|---|---|
| How do I model data? | Normalize into tables. Use foreign keys and constraints. | Group data read together under keys. Duplicate selectively. |
| How do I read it? | Joins, filters, ranges, aggregates, indexes | Exact key, or partition key + sort key range |
| What if a new query appears? | Often a new query or index | May need a secondary index, backfill or new item layout |
| How do I protect writes? | Constraints, transactions, row locks, isolation | Atomic conditional writes, bounded transactions |
| Can a read be stale? | Async replicas can lag | Eventually consistent by default. Strong reads available on the table and local indexes. |
| What limits growth? | A typical primary handles all writes. Sharding adds coordination. | Hot keys, index writes and scatter across many partitions |
| Where do I pay? | Compute, storage, I/O, replicas and operations | Item size, requests or provisioned capacity, indexes and replication |

**Other NoSQL options** — MongoDB for nested documents usually read together, Cassandra for distributed writes and ordered reads within a partition, a graph database for repeated multi-hop traversals. Check the specific engine's guarantees.

## 2. Work through a ticket sale

**Invariant** — At most one active booking per `(show_id, seat_id)`. A stale seat map is annoying. A second successful sale is a correctness bug.

| API | Postgres | DynamoDB |
|---|---|---|
| List seats in a section | Index on `(show_id, section_id, seat_id)` | Query `SHOW#id#SECTION#id` with sort key prefix `SEAT#` |
| Reserve A12 | Unique index on active bookings | Conditional update on the canonical seat item |
| My latest 20 bookings | Index on `(user_id, created_at, id)` | Query user partition in reverse time order |

**What I'd say** — “I'd start with Postgres. Booking joins users, shows and seats, and a unique index settles competing claims. I'll cache the seat map and recheck availability on the write. If the busiest show overwhelms the primary, I'll limit admission and measure lock waits before sharding.”

**What would change my answer?** Millions of independent lookups by known keys, stable queries and few cross-key rules favor DynamoDB. Switching databases alone won't let two buyers win the same seat.

## 3. Consistency questions interviewers ask

- **ACID** — Atomicity groups writes. Consistency preserves declared rules. Isolation controls concurrent effects. Durability preserves acknowledged commits under the configured failure guarantees.
- **Read-your-writes** — After checkout, return the committed result or use a primary read in Postgres or a strong base-table read in DynamoDB. A lagging replica or global secondary index might omit the new booking.
- **CAP** — During a network partition, can both sides keep answering every request successfully, or must one side refuse operations to preserve a single up-to-date view? Reject uncertain seat claims. Keep serving cached listings. CAP consistency means linearizability, distinct from ACID's integrity rules.
- **Retries** — A timeout can mean “committed, response lost.” Reuse an idempotency key, store the outcome atomically with the change and return it on retry. Uniqueness alone may tell a successful buyer “seat taken.”

## 4. Estimate before adding infrastructure

**Example** — 10M daily users × 20 reads/day ÷ 86,400 ≈ **2.3k average reads/s**. Assume a 10× peak → **23k reads/s**. A 90% cache hit rate on those reads leaves **2.3k reads/s** for the DB. Check the busiest key separately.

| Symptom | First move | Trade-off |
|---|---|---|
| Slow query | Check plan, index or key design | More indexes amplify writes |
| Repeated reads | Cache popular results or add replicas | Invalidation and lag |
| Sustained write saturation | Batch where safe, then distribute by a high-cardinality key | Cross-shard joins, ordering and transactions |
| One viral event | Queue admission or split independent units by section | Queue delay or fan-out on reads |

**Practice** — [[Design a File Storage Service Like Dropbox|Dropbox]]. Keep file bytes in object storage. File metadata by ID and versions by time fit DynamoDB. Complex sharing rules and queries across users, groups and folders make Postgres attractive. Which query would force a second index?

**Hello Interview** · [Data modeling](https://www.hellointerview.com/learn/system-design/core-concepts/data-modeling) · [Database choice](https://www.hellointerview.com/learn/system-design/in-a-hurry/key-technologies) · [CAP](https://www.hellointerview.com/learn/system-design/core-concepts/cap-theorem)
