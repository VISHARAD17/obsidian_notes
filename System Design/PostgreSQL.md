# PostgreSQL

[[SQL vs NoSQL]] · [[DynamoDB]]

> [!summary] 30-second answer
> “I'd use Postgres for ticketing. Users, shows and bookings are related, and a unique index can enforce one confirmed booking per seat. I'll index each user's booking history, serve stale-tolerant reads from replicas and keep checkout on the primary. The first things I'd watch during a sale are lock waits and primary write latency.”

## 1. Model the rule before the query

- `users(id)` → many bookings. `shows(id)` → many `seats(show_id, seat_id, section_id)`.
- Give seats a composite primary key `(show_id, seat_id)`. Reference it from bookings so a booking can't point to a nonexistent seat. Use `NOT NULL` for required keys.
- A primary key or unique constraint creates an index. Postgres doesn't automatically index the referencing side of a foreign key. Add one when the lookup or delete path needs it.

### Two buyers click A12 at once

A separate availability check followed by an unconditional insert races. Let the database decide which claim succeeds.

```sql
-- One-time setup. Cancelled bookings remain in history.
CREATE UNIQUE INDEX one_confirmed_seat
ON bookings (show_id, seat_id)
WHERE status = 'confirmed';

INSERT INTO bookings (show_id, seat_id, user_id, status)
VALUES (42, 'A12', 7, 'confirmed')
ON CONFLICT (show_id, seat_id) WHERE status = 'confirmed'
DO NOTHING
RETURNING id;
```

**One returned row** → this insert won once committed. **Zero rows** → a confirmed booking already exists. A concurrent insert can wait for the other transaction to commit or roll back. Check the request's idempotency record before reporting failure on a retry.

**What about five-minute holds?** Include both `held` and `confirmed` in the unique index predicate. Explicitly transition expired holds to `expired`. Confirm only if the hold still belongs to this buyer and hasn't expired. A time-dependent `now()` predicate can't maintain a partial index as time passes.

## 2. Design the index from the API

**“Show my next 20 bookings, newest first.”** Assume `created_at` and `id` are non-null and immutable. The cursor contains both values from the last row on the previous page.

```sql
CREATE INDEX booking_history
ON bookings (user_id, created_at DESC, id DESC);

SELECT id, show_id, seat_id, created_at
FROM bookings
WHERE user_id = $1
  AND (created_at, id) < ($2, $3)
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

- **Equality first, then ordering** — seek to one user and scan in order. `id` breaks timestamp ties. Omit the cursor condition on page one. Deep `OFFSET` still walks discarded rows.
- **Different query, different index** — “all bookings today” lacks the leading user filter. Consider an index starting with `created_at`. Avoid adding indexes without a measured need.

| Index | Reach for it when… |
|---|---|
| B-tree, default | Equality, ranges, sorting, top K |
| Partial | Only a subset matters, e.g. unprocessed jobs |
| Covering with `INCLUDE` | A frequent query can get all columns from the index. Visibility checks may still touch the table. |
| GIN | Searching inside JSONB, arrays or full-text documents |
| GiST with PostGIS | Nearby drivers, distance and spatial overlap |
| BRIN | Huge append-heavy tables whose physical order tracks time |

**Slow read?** Run `EXPLAIN (ANALYZE, BUFFERS)` on a safe representative query. Compare estimated vs actual rows, rows filtered, sorts and blocks read. A sequential scan can win when most rows match. `ANALYZE` here executes the statement. Each index costs space and extra work on writes.

## 3. Pick the smallest concurrency mechanism that works

| Problem | Tool | Catch |
|---|---|---|
| Never sell below zero | `UPDATE inventory SET qty = qty - 1 WHERE sku = $1 AND qty > 0 RETURNING qty` | Zero rows means unavailable or missing. A hot SKU still serializes writers. |
| Two editors overwrite each other | Optimistic check with `WHERE version = $expected` and increment version | On conflict, reload and reconcile |
| Decide using several existing rows | `SELECT … FOR UPDATE` inside a short transaction | Lock in stable order to reduce deadlocks. Missing rows aren't locked. |
| Rule spans a changing set of rows | Serializable transaction | Retry the entire transaction on serialization failure |

**MVCC** keeps row versions so ordinary readers and writers generally don't block each other. **Read Committed** is the default, with a fresh snapshot per statement. **Repeatable Read** gives a stable snapshot, but two transactions can read the same rule and update different rows to violate it (write skew). **Serializable** detects unsafe combinations and can abort one.

**Payment is external** — Commit a short-lived hold first. Call the provider with an idempotency key outside the transaction. Then confirm conditionally and write an outbox event in one transaction. A worker publishes it with retries. Deduplicate consumers and void or refund if payment succeeded after the hold expired.

## 4. Scale and recover

| Signal | Next move | Cost or failure mode |
|---|---|---|
| Connection count spikes | Bound concurrency with a pool such as PgBouncer | Requests queue when the pool fills |
| Read CPU saturates | Tune the query, cache, then add read replicas | Replica lag breaks immediate read-after-write |
| Updates cause table bloat | Check autovacuum and long-running transactions | Old snapshots delay reclaiming dead row versions |
| Large time-based history | Partition by date for pruning and retention | Partitions on the same primary still share write capacity |
| Writes saturate one machine | Batch, trim redundant indexes, scale up, then shard if needed | Sharding by show keeps seat claims local but scatters a user's history. One popular show can still dominate. |

**Failure follow-up** — Write-ahead logging (WAL) records changes before data pages are flushed. Replicas replay WAL. Async failover can lose recently acknowledged writes. Synchronous replication waits for a standby acknowledgment, adding latency and potentially blocking commits if no required standby is available. Fence the old primary before accepting writes on the new one. Keep backups and archived WAL for point-in-time recovery from accidental deletes.

**Review** · [Hello Interview — PostgreSQL](https://www.hellointerview.com/learn/system-design/deep-dives/postgres) · [Multicolumn indexes](https://www.postgresql.org/docs/current/indexes-multicolumn.html) · [Partial indexes](https://www.postgresql.org/docs/current/indexes-partial.html) · [Isolation](https://www.postgresql.org/docs/current/transaction-iso.html) · [Replication](https://www.postgresql.org/docs/current/warm-standby.html)
