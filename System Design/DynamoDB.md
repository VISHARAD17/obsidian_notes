# DynamoDB

[[SQL vs NoSQL]] · [[PostgreSQL]]

> [!summary] 30-second answer
> “I'd use DynamoDB for chat history because almost every read asks for the latest messages in one conversation. Partition by conversation ID, sort by timestamp plus message ID and query backwards. Most conversations spread naturally across partitions. I'd watch the busiest room because one viral room can throttle even when the table has spare capacity.”

**What it is** — AWS-managed key-value and document database. A good fit for predictable, low-latency lookups at high throughput. Frequent ad hoc joins, arbitrary filters or reporting queries make the model harder to maintain.

## 1. Start with the API, then choose keys

- **Partition key (PK)** — DynamoDB hashes this value to route data. Aim for many distinct, evenly busy keys. A million users won't help if one user gets half the traffic.
- **Sort key (SK)** — Optional. Orders items sharing a PK and supports range or prefix queries. With a composite key, the pair `(PK, SK)` uniquely identifies an item.
- **Item** — A record with attributes. Non-key attributes can vary. Keep items bounded at **400 KB** including attribute names. Store large files in S3 and keep the object key here.

### Ticketing example

One possible single-table layout. Each row below is an item. Pre-create one canonical item per seat and use a stable section ID.

| PK | SK | Other attributes |
|---|---|---|
| `SHOW#42#SECTION#A` | `SEAT#A12` | state, bookingId, buyerId |
| `SHOW#42#SECTION#A` | `SEAT#A13` | state, bookingId, buyerId |
| `USER#7` | `BOOKING#2026-12-25T09:00:00Z#B91` | showId, sectionId, seatId, state |

| Access pattern | Operation |
|---|---|
| Fetch A12 | `GetItem` with the full seat key |
| Show section A | `Query` its PK with `begins_with(SK, 'SEAT#')` |
| Latest 20 bookings | `Query` user PK, SK prefix `BOOKING#`, `ScanIndexForward=false`, `Limit=20` |
| Find booking by ID alone | Add a GSI keyed by booking ID on booking items, or write a lookup item for strong reads |

Use fixed-width UTC timestamps so strings sort chronologically. The booking ID breaks ties. Separate tables also work. Choose a single table when grouping the items simplifies common reads.

**Query vs Scan** — `Query` requires equality on the partition key and can narrow the sort key. `Scan` walks the table or index. A filter runs **after** reading, so filtering out 99% of items still consumes the read capacity. One query page evaluates up to **1 MB** before filtering. Pass `LastEvaluatedKey` back as `ExclusiveStartKey`, even after an empty filtered page, until the key is absent.

## 2. Prevent double booking

Use a single write Region for each show. The seat item is authoritative. A stale seat map is fine because the write checks the current state atomically.

```text
TransactWriteItems                              // pseudocode
  Update (SHOW#42#SECTION#A, SEAT#A12)
    SET state = CONFIRMED, bookingId = B91, buyerId = 7
    ONLY IF state = AVAILABLE
  Put (USER#7, BOOKING#<time>#B91) with seat details
    ONLY IF attribute_not_exists(PK)
```

- **Concurrent buyers** — Only one can change the available seat. If either action fails, neither change commits. For a single item, a conditional `UpdateItem` is enough.
- **Timeout** — Retry the identical transaction with the same `ClientRequestToken` within its 10-minute window. For longer retries, store a durable request ID and result in the transaction.
- **Limits** — Up to **100 distinct items / 4 MB** per transaction in one account and Region. `BatchWriteItem` can partially succeed. Retry unprocessed items with exponential backoff and jitter.
- **Expiring holds** — Allow a new claim if the current hold has expired. Check owner and expiry again on confirmation. TTL deletion can take days. Use TTL for cleanup of temporary records, never to release a seat on time.

## 3. Secondary indexes and freshness

| | GSI — Global Secondary Index | LSI — Local Secondary Index |
|---|---|---|
| Key | Can change PK and SK | Same PK, different SK |
| Reads | Eventually consistent only | Eventual or strong |
| Created | At table creation or later | At table creation only |
| Cost / limit | Separate throughput, extra writes and storage | Shares table throughput. 10 GB per PK across table and local indexes. |

- **Base table** reads default to eventual. Use `ConsistentRead=true` for immediate confirmation, or return the committed result. A GSI may briefly miss the booking.
- **Sparse GSI** — Only items with the index keys appear in the index. For a work queue, give open jobs `queueId` and `dueAt`. Remove these on completion. Avoid putting every open job under one hot `OPEN` key.
- **Projection** — Copy only attributes the query needs. Updating indexed data adds write cost. A throttled GSI can also throttle base-table writes.

## 4. Capacity math and hot keys

**On-demand** bills per request unit and suits variable traffic. **Provisioned** sets read/write capacity per second and supports auto scaling. Estimate with rounded item sizes.

| Operation | Capacity for one operation/s |
|---|---|
| Strong single-item read | 1 RCU per started 4 KB |
| Eventual single-item read | Half the strong read cost |
| Standard write | 1 WCU per started 1 KB |
| Transactional read / write | Twice the corresponding strong read / standard write units |

**Example** — 5,000 eventual reads/s of 6 KB items → `5,000 × 2 × 0.5 = 5,000 RCU`. 800 standard writes/s of 1.5 KB items → `800 × 2 = 1,600 WCU` before index writes.

**Will it throttle?** A physical partition is designed for up to **3,000 read units/s and 1,000 write units/s**. Those 1,600 WCU aimed at one item exceed a partition's write capacity. Adaptive capacity helps uneven traffic but can't split one item.

| Bottleneck | Fix | Cost |
|---|---|---|
| Hot seat map | Cache sections with short expiry | Briefly stale availability |
| Viral chat room | Add a shard suffix based on message ID | Query all shards and merge by time. A date bucket alone can still be hot today. |
| Thousands claiming A12 | Limit admission and keep one conditional authority | Queueing. Independent writable copies would allow double sales. |

## 5. Common follow-ups

**Downstream updates** — DynamoDB Streams retains changes for 24 hours, ordered per item. Use a consumer to update search or invalidate caches. Make processing idempotent because deliveries can repeat.

**Multi-Region** — Global tables default to eventual replication (MREC) with last-writer-wins conflict resolution. Two Regions can each accept a local claim before replication catches up. Route claims to one owner Region per show. [Multi-Region strong consistency (MRSC)](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/global-tables-mrsc.html) coordinates writes across Regions but **doesn't support transaction APIs**. The two-item booking transaction above won't work in that mode.

**Review** · [Hello Interview — DynamoDB](https://www.hellointerview.com/learn/system-design/deep-dives/dynamodb) · [Keys and capacity](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html) · [Read consistency](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html) · [Transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html) · [Limits](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Constraints.html) · [Global tables](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/V2globaltables_HowItWorks.html)
