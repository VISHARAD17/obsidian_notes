# Visharad’s backend interview reading guide

For Java backend and SDE-2 interviews. The examples cover OneScore lending, Standard Chartered regulatory systems and HydRA simulations.

## How to use this guide

1. Go in session order. Each numbered reading gives a time limit, the exact place to start and where to stop. **Skip everything outside the named passages.** Ignore installation steps and navigation lists unless a row explicitly requests them.
2. Click the source name. The link requests the selected passage in browsers that support text fragments. If it opens at the top, press **⌘F** on Mac or **Ctrl+F** on Windows/Linux and paste the phrase in backticks. If the first match is in a contents list, select that entry or advance to the matching section.
3. Close the tab and answer the question in the last column. If you can explain it with an example, move on immediately. If you get stuck, use the worked notes below the table. When asking for help, quote the reading ID, for example **04.2**.
4. The 57 selections take about **3 h 36 min** in total at the suggested pace. Practice is optional on the first pass. Budget another 10–20 minutes per session for a spoken answer and a diagram.

**Short on time?** Read sessions 01–05 for the OneCard project interview. Start at 06–08 for a Java and database round. Read 09–11 for Standard Chartered, 12 for deployment and 13–14 for HydRA. The claim checks and mock interview are at the end.

| Done | Reading | Session                                     | Evidence that you’re ready                                  |
| ---- | ------- | ------------------------------------------- | ----------------------------------------------------------- |
| [ ]  | 14 min  | 01 · Cadence and loan orchestration         | Trace a journey, a retry and a deployment                   |
| [ ]  | 11 min  | 02 · Lender APIs and ambiguous outcomes     | Explain a timeout after a successful payout                 |
| [ ]  | 13 min  | 03 · PostgreSQL and AWS DMS                 | Reconstruct a batch and reconcile a small example           |
| [ ]  | 10 min  | 04 · Redis notifications                    | Trace competing workers and a customer returning early      |
| [ ]  | 16 min  | 05 · SQS and Kafka                          | Size a queue and explain two duplicate-delivery cases       |
| [ ]  | 13 min  | 06 · Java and the JVM                       | Design a bounded worker pool and diagnose saturation        |
| [ ]  | 16 min  | 07 · Spring Boot and Micronaut              | Trace a request through a transaction and a tenant switch   |
| [ ]  | 19 min  | 08 · SQL and DynamoDB                       | Choose an index and a partition key for two access patterns |
| [ ]  | 13 min  | 09 · Drools and regulatory services         | Explain rule publication and reproduce a past decision      |
| [ ]  | 15 min  | 10 · Recovery and reusable workflows        | Diagnose an incident and identify the reusable abstraction  |
| [ ]  | 9 min   | 11 · JUnit, Mockito and the document parser | Design failure tests and evaluate extraction quality        |
| [ ]  | 25 min  | 12 · Docker, Kubernetes and AWS             | Roll out and drain a worker without losing work             |
| [ ]  | 20 min  | 13 · Python, Flask, FastAPI and TypeScript  | Walk from a browser request to a long-running simulation    |
| [ ]  | 22 min  | 14 · HydRA, Fortran, C++ and the paper      | Explain the method, benchmark and research contribution     |

Finish with the claim checks and mock interview. The diagrams and design exercises below are practice examples. Only describe a technique as shipped if you can explain where your team implemented it.

## 01 Cadence and loan orchestration

**Opening question.** “If your company already used Cadence, what did you build?”

> We already used Cadence, but each lender required new orchestration code. I built a common engine that used the recorded journey state and lender-specific JSON to select activities, transitions and recovery actions. Lender API adapters stayed in a separate service. We could reorder existing steps through configuration. A genuinely new capability still needed an activity and tests.

**Targeted reading · 14 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **01.1** [Cadence workflow](https://cadenceworkflow.io/docs/concepts/workflows#:~:text=durable%20execution%20function) · 2 min | `durable execution function` — Read the two opening paragraphs. Stop at Samples. | Which local state survives a worker restart? |
| **01.2** [Activity failures](https://cadenceworkflow.io/docs/concepts/activities#:~:text=Timeouts) · 6 min | `Timeouts` — Read Timeouts, Retries and the first paragraph of Long Running Activities. Skip Cancellation and routing. | Which clock covers queue delay? Which limits one attempt? Which errors should bypass retries? |
| **01.3** [Replay and deployment](https://cadenceworkflow.io/docs/java-client/versioning#:~:text=checksumAdded) · 6 min | `checksumAdded` — Read the first branch containing this change ID and the next cleanup example. Stop before Controlled Version Selection. | Why does an existing history need the old execution path? |

**Learn to draw this example.** These are illustrative step orders.

```text
Lender A    bank verification → offer → KYC → mandate → agreement
Lender B    offer → KYC → selfie → bank verification → mandate → agreement

Persisted business state + selected configuration
             ↓
   Journey engine selects the next permitted action
             ↓
   Cadence activity → integration service → lender API
             ↓
   Record outcome → advance, retry, reset, skip or expire
```

- **What does Cadence persist?** Workflow history allows a worker to reconstruct workflow state by replay. A business database can separately store customer-visible status. Identify which data your service reads from each and how a stale status is handled.
- **Why deterministic workflow code?** Replaying the same history must produce compatible workflow decisions. Direct network calls, wall-clock reads or a changing configuration can alter the path. Explain how recorded activity results, workflow timers and versioned inputs help.
- **Why several timeouts?** Schedule-to-start measures waiting for a worker. Start-to-close bounds one attempt. Schedule-to-close bounds the overall activity window, including waiting and retries. Heartbeats let the service detect a stalled long-running attempt. Establish which timeout your two-hour figure referred to.
- **What if a retry exhausts its budget?** Give one actual example of skipping a group, returning to a previous stage or expiring an offer. Explain what your configuration calls a namespace and how that differs from a Cadence deployment concept.
- **How would you change the order tomorrow?** Your first rollout left existing journeys untouched. For a future change, distinguish pinning a configuration version per application from versioning the workflow code itself. A JSON file in application resources is not evidence of live reconfiguration.

**Exercise.** Invent a six-step configuration on paper. Show a skippable step, a backward transition and a terminal failure. Reject missing destinations, an unreachable required step and a retry cycle with no exit. A permitted reset can form a legitimate cycle when it has a bounded retry count and a terminal outcome.

**Pass when** you can name one change requiring only configuration, one requiring code and one that could break replay. Explain the difference between building the shared engine and integrating L&T.

## 02 Lender APIs and ambiguous outcomes

**Targeted reading · 11 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **02.1** [HTTP methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods#:~:text=Safe%2C%20idempotent%2C%20and%20cacheable%20request%20methods) · 2 min | `Safe, idempotent, and cacheable request methods` — Compare just POST, PUT and DELETE in the table. Stop at Specifications. | Why does a second DELETE returning 404 not necessarily violate idempotency? |
| **02.2** [Safe retries](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/#:~:text=Same%20client%20request%20ID%2C%20different%20intent) · 5 min | `Same client request ID, different intent` — Read this subsection only. Skip EC2 command output. Then apply it to the payout scenario below. | What if a client reuses one ID with a different loan amount? |
| **02.3** [Row ownership](https://www.postgresql.org/docs/current/explicit-locking.html#:~:text=Row-Level%20Locks) · 4 min | `Row-Level Locks` — Read the opening paragraph and FOR UPDATE entry. Stop at FOR NO KEY UPDATE. Skip table locks. | If a database lock is released at commit, what must be recorded before calling the lender? |

**The hardest question.** “The lender transferred the money. The response timed out. Your database still says pending. What happens next?”

Your success lookup safely handles a repeat request **after success has been recorded**. If the response was lost, the local row cannot tell you whether the external side effect happened. Two callers can also read the same pending state concurrently. A good answer distinguishes those two races.

| Failure | Mechanism to discuss | Remaining question |
| --- | --- | --- |
| Two local workers start together | Atomic conditional update or unique operation key | Who recovers an abandoned claim? |
| Lender processes the call, response is lost | Stable partner-supported idempotency key or status inquiry | How long is the key retained? |
| Callback arrives twice or out of order | Deduplicate event IDs and check allowed state transitions | Can a late event overwrite a final state? |
| Partner offers neither inquiry nor idempotency | Mark the result unknown and escalate for reconciliation | Who authorizes another attempt? |

**Practice design.** Choose an operation key that distinguishes two legitimate loans for the same customer. Keep it stable across retries. Reject a different amount under the same key. Show how an old worker is stopped from overwriting a newer decision. A local transaction cannot roll back money already moved by a partner.

**Two-worker exercise.** Start with payout P1 in state READY. Workers A and B both read READY before either writes. Each then calls the lender. Why can two calls go out even if both eventually save the same result?

Try moving the claim before the network call. Both workers issue `UPDATE payout SET state = 'IN_FLIGHT' WHERE id = 'P1' AND state = 'READY' RETURNING id`. Only the worker that obtains a row and commits the claim proceeds. Assume a unique payout ID. Now let that worker die immediately before the call, then immediately after it. Both failures look the same in the local database. Explain which partner-side evidence lets you recover safely.

**Prepare one real integration story.** Compare SMFG and L&T on authentication, request mapping, partner error codes, callbacks, rate limits, testing and launch monitoring. Pick one incompatibility you personally solved. Explain where loan-charge calculation belonged and how you tested rounding. Use fictional payloads.

**Pass when** you can draw one success, one definite rejection and one unknown outcome, then identify exactly which protections the actual lender contract supported.

## 03 PostgreSQL and AWS DMS

**Targeted reading · 13 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **03.1** [Unlogged staging](https://www.postgresql.org/docs/current/sql-createtable.html#:~:text=Data%20written%20to%20unlogged%20tables) · 2 min | `Data written to unlogged tables` — Read this paragraph and the following sentence on sequences. Skip the CREATE TABLE syntax. | What would need rebuilding after an unclean shutdown? |
| **03.2** [Batch boundaries](https://www.postgresql.org/docs/current/plpgsql-transactions.html#:~:text=savepoints) · 3 min | `savepoints` — Read the paragraph mentioning exception handlers plus the first DO example at the top. Skip cursor loops. | What survives if the connection dies after the 17th successful range? |
| **03.3** [Count the right rows](https://www.postgresql.org/docs/current/plpgsql-statements.html#PLPGSQL-STATEMENTS-DIAGNOSTICS) · 2 min | `ROW_COUNT` — Read the GET DIAGNOSTICS example and the ROW_COUNT row only. Skip FOUND. | What does the count represent if UPDATE follows INSERT? |
| **03.4** [DMS task types](https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Tasks.Creating.html#:~:text=Capturing%20changes%20during%20migration) · 3 min | `Capturing changes during migration` — Read the opening process list and the Migration type row only. Skip console setup. | Can ongoing replication of a staging table see new writes made only to the original KYC table? |
| **03.5** [DMS validation](https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Validating.html#:~:text=During%20data%20validation) · 3 min | `During data validation` — Read the row comparison paragraph. Jump to Replication task statistics and scan the validation counters. Skip setup and engine-specific limitations. | Why can target validation pass while a customer is missing? |

**Reconstruct the path.** You and a senior DBA designed the strategy. Explain your own extraction SQL and backend changes separately from the DBA’s work. Select KYC IDs by lender, stage them, scan ranges of 10,000 staging IDs, flatten nullable references, join addresses to customers, write lender-specific output, then use DMS for transfer. Explain why the old customer row ID could point to someone else in another database and why routing by lender still matters with a customer number.

**Worked example.** In the old database, customer row 42 maps to customer number C-901. In the destination, row 42 belongs to C-655 and C-901 has row 817. Copying 42 into a new address record would attach it to the wrong person. Resolve the number in the original database, route by lender, then use that number to identify the customer. Verify its uniqueness within the lender.

**Batch control flow.** The simplified sequence below gives you everything needed to reason about the failure cases.

```text
Begin one PostgreSQL DO block
  For each staged ID range
    Start a block with an exception handler
      Insert distinct address matches for unprocessed IDs into the output table
      Update staging flags for that range
      Read ROW_COUNT and log it
    On a caught error, log the failure and continue to the next range
End the DO block without intermediate commits
```

| Interview question | What the batch design supports |
| --- | --- |
| Why synthetic IDs? | They provide indexed ranges for a stable staged worklist. Gaps and joins mean that 10,000 IDs need not yield 10,000 addresses. |
| Why unlogged tables? | Less WAL for rebuildable table data. After an unclean shutdown the contents can be lost. Know how you would rebuild them. |
| Was each batch committed independently? | A caught exception rolls back that inner block. Without a commit between iterations, earlier successes in the same DO block can still be lost if its transaction aborts. |
| Did failures retry automatically? | Failed rows remained eligible for another run. The loop moved on. Describe who initiated reruns, if known. |
| Were inserts counted correctly? | The script read ROW_COUNT after updating staging flags. It counted updated rows. Capture it immediately after the insert to count inserted rows. |
| Did DISTINCT prevent every duplicate? | It was scoped to a query. The same address could reappear across ranges or KYC sources. Define the correct business key before deduplicating. |
| Could DMS validation prove the extraction was correct? | It can compare eligible source and target data. Even a perfect copy of a staging table misses an address excluded upstream. |

**SQL exercise.** Predict the output on paper. You can also run this read-only example on a practice PostgreSQL instance.

```sql
WITH kyc(batch, customer_no, permanent, mailing, tax) AS (
  VALUES (1, 'C1', 10, 10, NULL::integer),
         (1, 'C2', 20, 21, 22),
         (2, 'C1', 10, NULL, NULL),
         (2, 'C3', NULL, NULL, NULL)
), refs AS (
  SELECT batch, customer_no, x.id
  FROM kyc CROSS JOIN LATERAL unnest(ARRAY[permanent, mailing, tax]) AS x(id)
  WHERE x.id IS NOT NULL
)
SELECT count(*) AS non_null_refs,
       count(DISTINCT (batch, customer_no, id)) AS per_batch_pairs,
       count(DISTINCT (customer_no, id)) AS global_pairs
FROM refs;
```

**Expected result** — 6, 5 and 4. Explain which customer disappeared, then remove one address from a toy lookup and show how an inner join can silently drop a reference. Design an anti-join in both directions to detect missing and extra associations. Count duplicates separately.

**Cutover exercise.** Describe the actual three-hour downtime, temporary fallback database and lack of independent reconciliation. Then propose a safer runbook with preflight counts, write pause, transfer, association checks, tenant-specific smoke tests and rollback criteria. For a low-downtime alternative, distinguish a full load from ongoing change data capture. Explain what would capture changes to the original tables if the DMS input were just a staged snapshot.

**Pass when** you can defend the 50M+ source count, describe a failure after batch 17 and say exactly what would survive.

## 04 Redis notifications

**Targeted reading · 10 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **04.1** [Sorted sets](https://redis.io/docs/latest/develop/data-types/sorted-sets/#:~:text=ZADD) · 3 min | `ZADD` — Read only the command descriptions for ZADD, ZRANGE and ZREM. Skip all client examples and leaderboards. | Which field is the timestamp? Can the same member be scheduled twice in one set? |
| **04.2** [Lock ownership](https://redis.io/docs/latest/develop/clients/patterns/distributed-locks/#:~:text=Correct%20Implementation%20with%20a%20Single%20Instance) · 5 min | `Correct Implementation with a Single Instance` — Read from the lock acquisition command through safe release. Stop at The Redlock Algorithm. | What prevents a paused worker from deleting a new owner's lock? |
| **04.3** [Atomic claims](https://redis.io/docs/latest/develop/programmability/eval-intro/#:~:text=atomic%20execution) · 2 min | `atomic execution` — Read that paragraph and the next benefit list. Stop before Getting started. Skip Lua setup and caching. | Why keep provider calls outside a script that claims due reminders? |

**Work through a timeline.** Suppose a customer leaves selfie verification at 10:00. A reminder becomes due at 10:30. At 10:29 the customer completes the step. Two workers poll at 10:30. Where is the latest journey state checked? What if completion occurs between that check and the provider call?

| Mechanism | What to explain |
| --- | --- |
| Sorted set | The score can represent the due timestamp. A stable member identifies the intended reminder. Adding an existing member updates its score. Insertion costs O(log N). A bounded score-range lookup costs O(log N + M) for M returned members at the start of the range. |
| Claiming work | Two workers can read the same due item. A short atomic operation could reserve it in an in-flight set. Removing before send risks loss. Sending before removal risks duplicates. |
| Expiring lock | A worker can pause past expiry. A unique owner token and atomic compare-and-release keep it from deleting another owner’s lock. They cannot undo a duplicate external send. |
| Sliding window | A timestamp log tracks individual sends. A sliding-window counter usually weights the previous bucket and adds the current one. Know which your code used, the key scope and whether checking and incrementing were atomic. |
| Recovery | Explain how expired reservations, Redis restarts and overdue reminders are handled. Recheck eligibility before retrying. Monitor oldest due age, send delay, suppressed reminders and duplicate sends. |

**Exercise.** With a 60-minute window, previous count 8, current count 3 and 15 minutes elapsed in the current bucket, the weighted estimate is 8 × 0.75 + 3 = 9. Would you allow the next send under a limit of 10? What if two workers ask simultaneously? Explain why a provider acknowledgement differs from delivery and from a customer returning.

**Measurement worksheet.** For each stage, define a drop-off as an eligible journey that fails to complete that stage within the same fixed window. Track users and journeys separately if one user can start several applications. Use the fictional counts for practice, then substitute verified figures if available.

| Stage | Eligible journeys before | Dropped before | Eligible journeys after | Dropped after |
| --- | ---: | ---: | ---: | ---: |
| Bank verification | 1,000 | 200 | 1,200 | 120 |
| Selfie verification | 500 | 150 | 500 | 120 |

The first rate fell from 20% to 10%, a 50% relative reduction. The second fell from 30% to 24%, a 20% relative reduction. Neither number measures the whole loan journey. Ask whether a holdout group, changing customer mix or simultaneous product changes affect attribution. Count additional funded loans separately from recovered stage completions.

**Pass when** you can compare Redis scheduling with a database due-time index and Cadence timers, then explain your actual choice and the failure it made harder.

## 05 SQS and Kafka

**Targeted reading · 16 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **05.1** [SQS duplicates](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html#:~:text=Amazon%20SQS%20at-least-once%20delivery) · 2 min | `Amazon SQS at-least-once delivery` — Read the short explanation of stored copies and deletion. Ignore navigation links. | Can a successful delete still be followed by a duplicate? |
| **05.2** [Visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html#:~:text=Setting%20and%20adjusting%20the%20visibility%20timeout) · 5 min | `Setting and adjusting the visibility timeout` — Read this subsection and Handling failures. In Best practices read the advice on extending timeouts. Skip quota figures. | How does a worker keep processing a slow request without deleting it early? |
| **05.3** [Dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html#:~:text=maxReceiveCount) · 3 min | `maxReceiveCount` — Read the redrive threshold paragraph and the first paragraph on retention. Skip policy syntax. | Why is a threshold of one risky? What should happen before redriving failed messages? |
| **05.4** [Kafka offsets](https://kafka.apache.org/41/design/design/#:~:text=Consumer%20Position) · 6 min | `Consumer Position` — Read the first two paragraphs. Jump to Message Delivery Semantics and read the consumer crash cases through the external-system caveat. Stop at Using Transactions. | What repeats if the database commit succeeds but the offset commit fails? |

**Separate the use cases.** In the OneScore example, Amazon SQS separates monthly CIBIL refresh scheduling from processing. Treat Kafka as a separate technology to compare. For interview practice, trace a refresh request from enqueue to acknowledgement. Discuss Experian or offer computation only if you can explain how those paths actually worked.

| Question | Amazon SQS | Apache Kafka |
| --- | --- | --- |
| How is progress recorded? | A consumer receives a message, processes it and deletes it using its receipt handle. | A consumer group commits the next offset for each partition. |
| Why can work repeat? | A worker dies before deletion or visibility expires. Standard queues can redeliver. | A consumer commits after the effect and crashes before the commit completes. |
| What controls parallelism? | Workers, in-flight capacity, downstream limits and FIFO message groups where applicable. | In a conventional consumer group, partitions bound active partition owners. |
| Where is order preserved? | Standard queues can reorder. FIFO ordering applies within a message group. | Within a partition. A stable partitioning strategy matters. |
| What about replay? | Deleted messages need another source for reconstruction. A DLQ holds failed work according to policy. | Consumers can seek to retained offsets. A replay must still be safe for external effects. |

**Design drill.** Use a fictional workload of 3.6 million refreshes in 10 hours. That requires 100 completions per second on average. At 400 ms per request, roughly 40 simultaneous calls sustain that rate under ideal conditions. A bureau limit of 80 calls per second caps ten-hour capacity at 2.88 million before retries. More workers alone cannot close that gap.

- Choose a logical key for user, bureau and refresh period. How would you represent an authorized second refresh?
- Distinguish long polling from visibility timeout. How would you extend a slow attempt, handle a poison message and control redrive?
- Decide when a result is durable enough to delete the message. What does a crash between the bureau response and persistence cost?
- If a Kafka group has six partitions and ten consumers, explain why four may be idle. What happens if processing finishes out of order inside one partition?

**Pass when** you can name the actual queue type, producer, consumer, peak window, bottleneck and alarm you would use. Mark any operational detail you did not own as unknown.

## 06 Java and the JVM

**Targeted reading · 13 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **06.1** [HashMap](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/HashMap.html#:~:text=load%20factor) · 3 min | `load factor` — Read the capacity, resizing and synchronization paragraphs. Stop before Nested classes. Skip method listings. | Why pre-size a map? Why is concurrent structural mutation risky? |
| **06.2** [Memory visibility](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/package-summary.html#:~:text=Memory%20Consistency%20Properties) · 4 min | `Memory Consistency Properties` — Read the happens-before bullets for volatile, locks, executor submission and Future.get. Skip class listings. | Which thread sees the result? Why can two volatile increments still lose an update? |
| **06.3** [Executor saturation](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html#:~:text=Core%20and%20maximum%20pool%20sizes) · 6 min | `Core and maximum pool sizes` — Read the first paragraph, then Queuing through Rejected tasks. Stop at Hook methods. | When does maximumPoolSize matter? What thread runs a rejected task under CallerRunsPolicy? |

**Be ready to write small examples.**

| Question | Answer to build on |
| --- | --- |
| Why did a HashMap lookup fail after an update? | The fields used in equality or hashing may have changed after insertion. Explain the equals/hashCode contract and use stable keys. |
| Why can two callers pass a check on a ConcurrentHashMap? | Individual operations can be safe while a sequence races. Use an atomic per-key operation where appropriate. A JVM-local map cannot coordinate replicas. |
| Is a volatile counter safe? | Visibility and ordering do not make a read-modify-write increment atomic. Compare AtomicInteger, synchronized and a database constraint across processes. |
| Why can a service run out of memory while the pool looks healthy? | An unbounded executor queue can retain tasks and payloads. With an unbounded queue, increasing maximum pool size may have no useful effect. |
| How would you aggregate two partner calls? | Sketch CompletableFuture with an explicit executor, independent deadlines, partial failure handling and a caller budget. Timing out a future does not guarantee cancellation of the remote work. |
| When would streams make this worse? | Side effects, blocking work in a shared pool, unbounded input or a need for explicit backpressure. Compare a loop and a bounded executor. |
| Why use BigDecimal for charges? | Represent decimal amounts exactly, define rounding and scale at business boundaries, and distinguish numerical comparison from scale-sensitive equality. |
| What would you inspect during rising latency? | Compare request rate, queue depth, pool wait, downstream latency, CPU, allocation rate and GC pauses. Thread dumps help identify blocked threads. Heap profiles help identify retained objects. |

**Exercise.** Design a Java worker for bureau calls with an upstream quota, a bounded queue and a small DB pool. Explain whether CallerRunsPolicy is safe on the submitting thread, how you signal overload, how exceptions surface, and how you drain during shutdown. Describe deadlock if every worker waits for a child task in the same saturated pool.

**Pass when** you can explain one production bottleneck using a real symptom, one suspected cause you ruled out and a measurement that changed your mind.

## 07 Spring Boot and Micronaut

**Targeted reading · 16 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **07.1** [Spring Boot startup](https://docs.spring.io/spring-boot/reference/using/auto-configuration.html#:~:text=Gradually%20Replacing%20Auto-configuration) · 3 min | `Gradually Replacing Auto-configuration` — Read the opening datasource example and this subsection. Stop at Disabling Specific Auto-configuration Classes. | What happens when you supply your own DataSource bean? |
| **07.2** [Transaction proxies](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html#:~:text=only%20external%20method%20calls) · 3 min | `only external method calls` — Read the self-invocation paragraph and the immediately following alternative. Skip the AspectJ configuration. | Why can a call from one method to another on the same object miss a transaction? |
| **07.3** [Rollback rules](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/rolling-back.html#:~:text=In%20its%20default%20configuration) · 2 min | `In its default configuration` — Read this paragraph on exceptions only. Skip XML and custom rules. | Which exceptions trigger rollback by default and what changes if a method catches one? |
| **07.4** [Micronaut beans](https://micronaut-projects.github.io/micronaut-core/latest/guide/#:~:text=How%20Does%20it%20Work%3F) · 4 min | `How Does it Work?` — From the contents open 3.2 and read until The BeanContext. Read one Java example under Bean Qualifiers. Skip Groovy and Kotlin. | When are bean definitions generated? How would you choose between two lender clients? |
| **07.5** [Micronaut I/O](https://micronaut-projects.github.io/micronaut-core/latest/guide/#:~:text=Using%20%40ExecuteOn) · 4 min | `Using @ExecuteOn` — Read the first Java example and its thread-pool explanation. Then open Declarative HTTP Clients with @Client and read just the first Java interface. | Where should a blocking partner call run and why? |

**Prepare a factual mapping.** Write down the service, framework, JDK, data access library and one class you changed. Identify which services actually used Spring Boot and which used Micronaut. Both being listed in Skills tells the interviewer little about what you built.

- **Startup.** Explain constructor injection, bean scope, qualifiers and configuration binding. Spring Boot applies conditional auto-configuration. Micronaut generates bean definitions at compile time. Avoid absolute claims about reflection, startup speed or memory without measurements.
- **Request path.** Draw controller → validation → service → repository → response. Where do you assign lender context, validate inputs, map errors, attach a correlation ID and set downstream timeouts?
- **Transaction boundary.** Explain proxy interception, self-invocation in Spring's default proxy mode, default rollback behavior for unchecked exceptions, propagation and isolation. A caught exception can change what the interceptor sees. A new transaction may need another pooled connection.
- **Tenant routing.** Select the tenant before acquiring a connection. Reject missing or conflicting context. Explain how a pooled thread could retain a previous request’s tenant, why async execution can lose thread-local context and where cleanup belongs.
- **Blocking work.** Distinguish worker threads from event-loop threads. Explain why blocking database work or a partner call can stall unrelated requests, and why holding a database transaction open during a remote call is risky.
- **Data access.** If you used an ORM, explain lazy loading, N+1 reads and a query that fixes them. If you used SQL directly, explain parameter binding, result mapping and pool sizing instead.

**Exercise.** A request for lender B follows a request for A on a reused thread. Both databases have customer 42. Write tests for missing context, leaked context, asynchronous handoff and a failed transaction. Explain what should happen before a query is sent.

**Pass when** you can explain one real framework decision, trace an exception to its HTTP response and identify the code that opens and closes the transaction.

## 08 SQL and DynamoDB

**Targeted reading · 19 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **08.1** [Query plans](https://www.postgresql.org/docs/current/using-explain.html#:~:text=EXPLAIN%20ANALYZE) · 6 min | `EXPLAIN ANALYZE` — Open the subsection with this title. Read the first join plan and its explanation of rows and loops. Stop before parallel query examples. | If a node averages 4 rows over 25 loops, how much work did it return? |
| **08.2** [Isolation](https://www.postgresql.org/docs/current/transaction-iso.html#:~:text=Read%20Committed%20Isolation%20Level) · 5 min | `Read Committed Isolation Level` — Read through the bank-account and website examples. Stop before Repeatable Read. | Why does the second writer recheck its WHERE condition? |
| **08.3** [Deadlocks](https://www.postgresql.org/docs/current/explicit-locking.html#:~:text=Deadlocks) · 3 min | `Deadlocks` — Read the two-account example and prevention advice. Stop before Advisory Locks. Do not reread the row-lock table. | What order should two services use when updating the same pair of accounts? |
| **08.4** [Partition design](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html#:~:text=The%20primary%20key) · 3 min | `The primary key` — Read the opening explanation of simple and composite keys and uneven access. Stop at the list of linked topics. | Why does putting every pending request under one key create a bottleneck? |
| **08.5** [Read consistency](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html#:~:text=Eventually%20consistent%20reads) · 2 min | `Eventually consistent reads` — Read through Strongly consistent reads. Stop before Global tables read consistency. | Where can you request a strongly consistent read after a write? |

**PostgreSQL drill.** Given a shared practice table, return each customer's most recent successful refresh from a particular bureau. Explain why the final tie-breaker matters.

```sql
WITH refresh_history(tenant_id, customer_no, bureau, status, refreshed_at, id) AS (
  VALUES (1, 'A', 'CIBIL', 'SUCCESS', DATE '2025-06-01', 10),
         (1, 'A', 'CIBIL', 'SUCCESS', DATE '2025-06-01', 11),
         (1, 'A', 'CIBIL', 'FAILED',  DATE '2025-06-02', 12),
         (2, 'A', 'CIBIL', 'SUCCESS', DATE '2025-06-03', 13),
         (1, 'B', 'CIBIL', 'SUCCESS', DATE '2025-06-01', 14),
         (1, 'B', 'OTHER', 'SUCCESS', DATE '2025-06-03', 15)
), ranked AS (
  SELECT customer_no, refreshed_at, id,
         row_number() OVER (
           PARTITION BY customer_no ORDER BY refreshed_at DESC, id DESC
         ) AS rn
  FROM refresh_history
  WHERE tenant_id = 1 AND bureau = 'CIBIL' AND status = 'SUCCESS'
)
SELECT customer_no, refreshed_at, id FROM ranked WHERE rn = 1 ORDER BY customer_no;
```

**Expected result** — A gets 11 and B gets 14. Explain why 12, 13 and 15 must be excluded before ranking.

For a larger practice table, try a partial B-tree index on `(tenant_id, bureau, customer_no, refreshed_at DESC, id DESC)` restricted to successful rows. Explain how the query changes if only a single customer's latest result is needed. Compare plans on representative test data. Check actual versus estimated rows, loops, scans, sorts and buffers. EXPLAIN ANALYZE executes the statement.

**Concurrency follow-ups.** At PostgreSQL Read Committed, successive statements can see different committed snapshots. Explain what happens when two transactions claim a pending row using a conditional UPDATE. Compare a version column, SELECT FOR UPDATE and a unique constraint. Practice acquiring two rows in opposite orders, explain deadlock detection, and propose a consistent order and bounded whole-transaction retries.

**Three short database labs.** Work through each on paper first.

1. **Index selection.** A million-row table has a status index and 92% of rows are successful. Why might a sequential scan win when returning all successful rows? Contrast that with retrieving one customer's last three successful refreshes. An index must save enough page reads or sorting to justify its cost. Every additional index adds write and storage overhead.
2. **Concurrent spending.** Start with a balance of 100 and two requests for 80. Both can pass a separate balance check. Instead, have each attempt a single conditional decrement where the current balance is at least 80. At Read Committed the second writer waits for the first, then rechecks the updated row if the first commits. One succeeds and 20 remains. Explain why repeated delivery of the same request still needs an operation ID.
3. **Pool exhaustion.** Ten replicas with 20 connections apiece can request 200 connections. A database budget of 120 cannot satisfy all of them. Account for rolling deployments and reserve capacity for administration. Compare checkout wait time with query time before increasing a pool limit.

**DynamoDB drill.** For a hypothetical refresh history, start with the reads. A partition per customer and bureau, with an ordered timestamp and request ID in the sort key, can support recent history. A second access pattern such as pending requests by time may need another index. A single partition key called PENDING could become hot.

- Query versus Scan. Explain why filtering after reading can still consume read capacity.
- A conditional write can prevent overwriting a key. Explain how you handle conditional failure and a retry with different content.
- A global secondary index cannot supply a strongly consistent read. What would a just-created record look like through a lagging index?
- When would you prefer PostgreSQL? Give an example needing relational joins, constraints or flexible reporting. Explain what you gain and what you give up.

**Pass when** you can write a join, an anti-join, a window query and a conditional update, then model one of those access patterns in DynamoDB. Identify whether your DynamoDB experience was production, a project or study.

## 09 Drools and regulatory services

**Targeted reading · 13 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **09.1** [Drools sessions](https://kie.apache.org/docs/10.1.x/drools/drools/rule-engine/index.html#:~:text=KIE%20sessions) · 5 min | `KIE sessions` — Read the session overview and the first Stateless KIE sessions example. Skip globals. Jump to Stateful KIE sessions for the first two paragraphs. | Which session suits a one-off assessment? When could old facts leak into a later decision? |
| **09.2** [Drools conflicts](https://kie.apache.org/docs/10.1.x/drools/drools/rule-engine/index.html#:~:text=Salience%20for%20rules) · 3 min | `Salience for rules` — Read the definition and first example. Stop at Agenda groups for rules. | Does giving one rule higher priority prevent the other rule firing? |
| **09.3** [Spreadsheet rules](https://docs.drools.org/7.74.1.Final/drools-docs/html_single/#:~:text=RuleTable%20definitions) · 5 min | `RuleTable definitions` — Use section 16.7.2.2 in the 7.74 manual. Focus on CONDITION, ACTION and the data rows. Stop at 16.7.2.3. Skip this source if your code parsed XLSX itself. | Which rows define the rule template and which rows produce individual rules? |

**Explain the boundary.** The regulatory service accepted rule definitions in JSON and XLSX. Walk through where a business author edited a rule, how your application parsed it, which part Drools interpreted and how the decision reached the assessment service. Establish whether JSON was your own schema, translated to rules, or loaded as facts. Avoid implying that every input was natively executable.

| Concept | Example question |
| --- | --- |
| Facts, rules and agenda | When an assessment matches two rules, what activates and what fires? |
| Stateful vs stateless sessions | Does one assessment need prior facts? How do you isolate customers and release session resources? |
| Rule priority and conflict | If one rule approves and another requests review, what domain policy wins? Does order alone implement it? |
| Re-evaluation | Can updating a fact reactivate a rule? How do you prevent a cycle or a duplicate side effect? |
| Versioning | Can you reconstruct which rules and inputs produced an assessment six months ago? |
| Performance | How would you distinguish rule compilation time, fact matching, database reads and downstream latency? |

**Exercise.** Build a fictional decision table with country, assessment type and missing-document flag. Include a threshold boundary, conflicting rows, an empty cell and an invalid value. Describe validation, approval, a dry run against historical cases, rollout and rollback. Mark which controls you actually implemented.

**Pass when** you can explain why a rules engine was worth its operational complexity compared with code or a table lookup. For the 90% time reduction and $2M annual savings, separate the program outcome from the component you owned.

## 10 Recovery and reusable workflows

**Targeted reading · 15 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **10.1** [AWS retry design](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/#:~:text=Retries%20and%20backoff) · 7 min | `Retries and backoff` — Read the nested-call example and the cap on backoff. Then read the first two paragraphs of Jitter. Skip the introduction and conclusion. | Why can simultaneous retries deepen an outage? |
| **10.2** [Circuit breakers](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/circuit-breaker.html#:~:text=Issues%20and%20considerations) · 4 min | `Issues and considerations` — Read Intent, this list and the first architecture diagram. Stop at Implementation using AWS services. | Which calls get blocked? What happens to transactions already awaiting a response? |
| **10.3** [Outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html#:~:text=Using%20an%20outbox%20table%20with%20a%20relational%20database) · 4 min | `Using an outbox table with a relational database` — Read the dual-write failure in Motivation and this diagram. Stop before Using change data capture. Skip code samples. | How can the relay still emit duplicates after a successful database commit? |

**Reconstruct one Standard Chartered incident.** Draw the exact point of failure. Explain how you detected it, which records were affected, what the customer saw, the temporary mitigation and the engineering change. Give the interviewer a concrete transaction state instead of the phrase “self-healing.”

- **Retry** handles a potentially transient failure under a deadline. Separate validation failures, throttling, network failures and ambiguous timeouts. Three attempts at each of three nested layers can create 27 downstream attempts. Identify one layer that should own the budget.
- **Circuit breaker** temporarily stops calls to a failing dependency. Explain closed, open and half-open states. Who fixes the transactions that were already pending?
- **Reconciliation** compares records with an authoritative outcome, resolves safe discrepancies and escalates ambiguous cases. Explain the actual comparison key, trigger, source of truth and repair action. If you only retried pending work, describe that precisely.
- **Transactional outbox** writes an event alongside the business change in one local transaction. A separate relay may publish twice. A consumer still needs duplicate handling. Prepare this as a design alternative unless you shipped it.
- **Operational ownership** means naming a signal that led to a specific action. Use your post-launch support for SMFG or L&T. Reconstruct one alert or stalled journey, what you queried and how you determined recovery.

**Framework exercise.** Sketch the Standard Chartered workflow API from memory. What did all three teams reuse? Show one extension point, a task lifecycle and how you introduced a breaking change. Explain how this framework differed from OneCard's Cadence engine. Avoid combining two employers' designs.

**Pass when** you can explain why incidents fell, what you counted as an incident and how you know teams adopted the framework.

## 11 JUnit, Mockito and the document parser

**Targeted reading · 9 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **11.1** [JUnit parameterized tests](https://docs.junit.org/current/writing-tests/parameterized-classes-and-tests.html#:~:text=Parameterized%20Classes%20and%20Tests) · 4 min | `Parameterized Classes and Tests` — Read the first @ParameterizedTest example, then Consuming Arguments → Parameterized Tests. Stop at Parameterized Classes. Skip build configuration. | How could one test cover three different lender step orders? |
| **11.2** [Mockito](https://site.mockito.org/#:~:text=now%20you%20can%20verify%20interactions) · 3 min | `now you can verify interactions` — Read the two adjacent examples for verify and stubbing. Stop at More info. Skip installation. | What is the difference between returning a canned response and checking whether a send occurred? |
| **11.3** [Parser evaluation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html#:~:text=The%20precision%20is%20the%20ratio) · 2 min | `The precision is the ratio` — Read only the precision, recall and F-beta definitions. Skip the parameter list and averaging options. | Which metric penalizes missed required fields? Which penalizes invented fields? |

**Test design drill.** Name the smallest useful test for each scenario and what it cannot prove.

| Scenario | First test | Also verify |
| --- | --- | --- |
| A lender skips an optional step | JUnit parameterized cases over status, config and expected transition | Invalid configs and terminal states |
| Lender times out after success | Stub an ambiguous response with Mockito | An integration test must check the actual partner contract or a faithful simulator |
| Customer completes selfie before send | Use a controllable clock and verify the provider is not called | Race between eligibility check and provider call |
| Two workers claim one reminder | Run competing workers against a test Redis instance | Expiry, delayed worker and restart |
| Tenant B follows tenant A | Reuse the same executor thread with two isolated test databases | Both reads and writes, including failures |
| Database insert succeeds, acknowledgement fails | Deliver the same logical message again | Exactly one intended business effect |

Explain mock versus spy, stubbing versus verification, argument capture and how excessive interaction assertions make tests brittle. Show a case where a real database constraint is the only convincing evidence. Prefer a controlled clock or deterministic synchronization over sleeps.

**Hackathon story.** Explain the document type, input quality, preprocessing, extraction technique, schema, validation and one case that failed. Distinguish OCR, explicit rules and model inference. Name a model only if you used it. Explain your personal contribution in a team of any size.

**Practice calculation.** If a parser returns 90 fields, 81 correct, with 100 expected, precision is 81/90 = 90% and recall is 81/100 = 81%. Explain why one incorrect amount can matter more than several missing optional fields. These are exercise numbers.

**Pass when** you can write a small parameterized test, explain why a mock can pass while production fails and give a two-minute parser demo without relying on the word AI.

## 12 Docker, Kubernetes and AWS

**Targeted reading · 25 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **12.1** [Docker](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/#:~:text=What%20a%20container%20is) · 4 min | `What a container is` — Read through What an image is. Stop at Where images come from. Skip installation and labs. | What differs between two containers launched from the same image? |
| **12.2** [Kubernetes probes](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/#:~:text=When%20to%20use%20each%20probe) · 4 min | `When to use each probe` — Read the three short subsections for startup, liveness and readiness. Stop before Check mechanisms. | Which failure removes a pod from service traffic, and which triggers a restart? |
| **12.3** [Rolling deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#:~:text=Max%20Unavailable) · 4 min | `Max Unavailable` — Read Max Unavailable and Max Surge plus the first example under Rolling Update Deployment. Skip subsequent YAML. | With three desired replicas, zero unavailable and one surge, how many extra pods can start before an old one is removed? |
| **12.4** [EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/concepts.html#:~:text=Features%20of%20Amazon%20EC2) · 3 min | `Features of Amazon EC2` — Scan only Instances, AMIs, Instance types, Instance store volumes and EBS volumes. Skip pricing and console instructions. | What can be recreated from an image and what data requires separate storage? |
| **12.5** [S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#:~:text=S3%20Versioning) · 4 min | `S3 Versioning` — Use the headings Objects, Keys, S3 Versioning and Version ID. Stop at Bucket policy. Skip storage classes. | When a second simulation writes the same key, how can the UI still retrieve the first result? |
| **12.6** [Lambda polling](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html#:~:text=Understanding%20polling%20and%20batching%20behavior) · 3 min | `Understanding polling and batching behavior` — Read this section up to Using provisioned mode. Skip the sizing formulas and configuration screens. | Who polls SQS, who deletes messages and when can records return? |
| **12.7** [Lambda failures](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html#:~:text=Implementing%20partial%20batch%20responses) · 3 min | `Implementing partial batch responses` — Read the default behavior and the ReportBatchItemFailures option. Stop before the activation instructions. Skip CLI and code samples. | One out of ten records fails. How do you avoid repeating the other nine in a standard queue? |

| Service | What to understand | Interview prompt |
| --- | --- | --- |
| **EC2** | Instance, image, network rules, attached storage, instance role and replacement | If a HydRA machine dies during a simulation, where are the inputs and which work must be repeated? |
| **S3** | Object keys, permissions, versioning, lifecycle and temporary access | Design storage for inputs and results without exposing one student's files to another. |
| **Lambda** | Event source mappings, batches, concurrency, partial batch failure and idempotency | One record fails in a batch of ten. Which messages will be retried under your configuration? |
| **DMS** | Endpoints, mappings, full load, ongoing changes and task monitoring | What did the SQL prepare, what did DMS copy and what required an application change? |
| **SQS** | Age of oldest message, visible backlog, in-flight work and failed deliveries | Why might low CPU coexist with a growing queue? |

**Container questions.** Describe an image layer, a writable container layer, persistent volumes, build-time versus runtime settings and a multi-stage build. Where are logs collected? Explain how CPU throttling and a memory limit can affect a JVM even when its heap looks reasonable.

**Deployment exercise.** Draw a Deployment with three replicas. Choose a rollout policy, resource requests, limits and a termination grace period. A startup probe protects slow initialization, readiness controls eligibility for service traffic, and repeated liveness failures can trigger restarts. An external dependency outage should not automatically restart the entire fleet.

For a queue consumer, removing a pod from service endpoints does not make it stop polling. On shutdown, stop accepting work, finish or safely relinquish in-flight items, acknowledge completed work and close clients. What if a pod terminates after a database commit and before message deletion?

**Pass when** you can distinguish what you deployed yourself from platform-team responsibilities. Explain one real deployment or rollback and the metrics you watched.

## 13 Python, Flask, FastAPI and TypeScript

**Targeted reading · 20 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **13.1** [Python tasks](https://docs.python.org/3/library/asyncio-task.html#:~:text=Coroutines) · 5 min | `Coroutines` — Compare the sequential await and create_task timing examples. Read the first paragraph of Awaitables. Skip task groups and cancellation APIs. | Why can two sleeps take either three seconds or two seconds? |
| **13.2** [FastAPI](https://fastapi.tiangolo.com/async/#:~:text=Path%20operation%20functions) · 4 min | `Path operation functions` — Read In a hurry? and the Path operation functions and Other utility functions subsections near the bottom. Skip the burger analogy. | When does the framework use a thread pool? What if an async handler directly calls a blocking helper? |
| **13.3** [Flask](https://flask.palletsprojects.com/en/stable/async-await/#:~:text=Background%20tasks) · 3 min | `Background tasks` — Read Performance and Background tasks. Stop before When to use Quart instead. Skip extension details. | Why might a task launched in an async Flask view disappear once the response is sent? |
| **13.4** [TypeScript](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#:~:text=Discriminated%20unions) · 5 min | `Discriminated unions` — Read the shapes example, then the first switch under Exhaustiveness checking. Skip everything before these sections. | If a new CANCELLED state is added, how can the compiler identify code that forgot to handle it? |
| **13.5** [React](https://react.dev/learn/state-as-a-snapshot#:~:text=State%20over%20time) · 3 min | `State over time` — Read the delayed alert example and its explanation. Skip the end-of-page challenges. | Why might a callback see the previous simulation ID? |

**Trace the actual HydRA implementation first.** Where did parameters enter, how did Python invoke the solver, where did outputs go, and what did the UI render? Distinguish an executable, native binding and separate service. Only one may match your implementation.

| Question | Minimum answer |
| --- | --- |
| Why can an async handler still block? | A CPU-heavy calculation or blocking library call on the event-loop thread delays unrelated tasks. Awaiting I/O yields control. An async function alone does not parallelize numerical code. |
| When use threads or processes? | For conventional GIL-enabled CPython, threads can overlap blocking I/O. Consider processes or native code for CPU-heavy work. Check whether a native extension releases the GIL. Include transfer overhead. |
| How do Flask and FastAPI differ here? | WSGI Flask still occupies a worker for a request even with an async view. In FastAPI, normal synchronous routes run in a thread pool. Blocking calls made directly inside async code need explicit attention. |
| How would you expose a 20-minute solver run? | As a proposed design, validate inputs, return a job ID, execute outside the request, persist status and result references, and expose progress, timeout and cancellation. |
| What does TypeScript guarantee about an HTTP response? | Types disappear at runtime. Validate incoming data and narrow unknown values. Use a discriminated union for pending, completed and failed states. |
| What if an older response arrives last? | Associate responses with a request or job ID, cancel stale requests when possible, and prevent an earlier result from replacing the selected run. |

**Exercise.** Sketch a run-submission API and a status API. Define duplicate submission, invalid mesh, timeout and successful result behavior. How do two simultaneous users avoid overwriting the same output file? What changes if the process dies after producing a result but before publishing status?

**Pass when** you can explain the real frontend-to-solver path and separately propose one change to support more concurrent students.

## 14 HydRA, Fortran, C++ and the paper

**Targeted reading · 22 min**

| Source and time | Read only these parts | Answer before moving on |
| --- | --- | --- |
| **14.1** [OMAE paper](https://www.researchgate.net/publication/374135996_Comparison_Between_Experiments_and_Simulations_for_a_Ship_Maneuvering_in_Waves#:~:text=TURNING%20CIRCLE%20TRAJECTORY) · 9 min | `TURNING CIRCLE TRAJECTORY` — In the public full text, read the abstract, Figure 8 and its discussion, Figure 10 and section 5, Conclusion. Stop before acknowledgments. Skip derivations on the first pass. | Where did measurements disagree? Which missing motion did the authors identify? |
| **14.2** [ASME comparison](https://omae.secure-platform.com/a/solicitations/190/sessiongallery/13822/application/100687#:~:text=Hydrodynamic%20Response%20Analysis%20of%20Ultra-Deep%20Water) · 3 min | `Hydrodynamic Response Analysis of Ultra-Deep Water` — Read only the abstract and author list. Skip the presenter biography. Identify the load cases and quantities being compared. | Does the abstract provide a runtime benchmark you can attribute to your own work? |
| **14.3** [IIT Madras](https://www.mavlab.in/#:~:text=Tools%20we%20build%20and%20share) · 1 min | `Tools we build and share` — Read only the HydRA entry. Stop at MAVSim. | What can users simulate with the platform? |
| **14.4** [Fortran arrays](https://fortran-lang.org/learn/quickstart/arrays_strings/#:~:text=Array%20declaration) · 4 min | `Array declaration` — Read Array declaration through Array slicing, including the note on column-major order. Stop before Allocatable (dynamic) arrays. Skip strings. | Which subscript varies fastest in a contiguous Fortran array? |
| **14.5** [C++ ownership](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#:~:text=R.1%3A%20Manage%20resources%20automatically) · 5 min | `R.1: Manage resources automatically` — Read the first bad and corrected RAII examples under R.1. Then read the opening rule under R.20 and R.21. Skip enforcement notes. | Why does a resource wrapper release its buffer on an early return? When is shared ownership necessary? |

**Explain the physics in plain language.** Picture the hull divided into panels. Your description involves evaluating the contribution of larger quadrilateral panels so that some cases need fewer elements. Draw where the unknowns live, what each panel contributes and what approximation gets worse as panels grow. Explain how you established acceptable accuracy. Do not generalize the comparison to all finite element solvers.

**Questions that distinguish engineering from a benchmark claim**

1. Did you implement a published method, adapt a lab algorithm or derive it? Which function, data structure or numerical step was yours?
2. Was the bottleneck assembling interactions, solving equations, reading meshes or writing results? If every panel interacts with every other panel, halving the panel count quarters the number of ordered pairs. Explain why that alone cannot predict wall time.
3. What assumptions break for the geometries or wave conditions outside your tested cases? How did you compare results as you refined the mesh?
4. What did “50% lower compute” mean in units? CPU-seconds, peak memory, panel count and infrastructure spend measure different things.
5. Could a researcher add a new model without editing the solver core? Name the interface, input contract or extension point and one actual extension. If you have no example, drop the generic architecture claim.

**Benchmark worksheet.** For practice, assume a baseline of 100 seconds and 400 CPU-seconds, versus 75 seconds and 200 CPU-seconds on the same machine at the same error tolerance. Calculate speedup and compute savings. These are fictional inputs. Use verified measurements for interview claims.

| Quantity | Baseline | Your implementation |
| --- | --- | --- |
| Solver, version and physical assumptions | ___ | ___ |
| Geometry, sea state and target accuracy | ___ | ___ |
| Hardware, thread count and compiler settings | ___ | ___ |
| Panels, repetitions and elapsed time | ___ | ___ |
| CPU time or peak memory, including units | ___ | ___ |
| Error against the reference on the same cases | ___ | ___ |

**Language drill.** Explain why looping over the first index in the inner loop helps locality for a typical contiguous Fortran array. Contrast a C++ row-major built-in array. Discuss precision, array bounds, copies at a language boundary and who owns each buffer. For C++, write a small example using vector, const reference and RAII. Contrast unique and shared ownership, move and copy, and iterator invalidation on reallocation. C++ is listed in Skills. You need a separate example if HydRA did not use it.

**Publication drill.** In section 5 the authors report only partial agreement. Their three-degree-of-freedom simulation omitted roll and first-order wave motions. Keep this limitation separate from the speed comparison. Your co-authored study compares maneuvering simulations with physical model experiments. Rehearse one plot, what diverged and why. Explain your contribution to the project award independently. The other ASME submission alone does not establish your performance advantage over either commercial solver. Confirm the spelling **Ansys Aqwa** and whether those tools were accuracy references or actual timed baselines.

**Pass when** you can explain the algorithm in 30 seconds to a backend interviewer, then defend one benchmark and one experimental observation for five minutes.

## Claim checks

Complete these before memorizing a pitch. A strong answer names a source, scope, comparison and limitation. An engineering estimate is useful when labeled honestly. Use only aggregate, non-sensitive information.

| Resume claim | What to establish | If the evidence is incomplete |
| --- | --- | --- |
| 3 months → 4 weeks | SMFG had four engineers. L&T had two. These were development windows. The separate engine build took about 1–1.5 months. | Say which two integrations you compared. Do not imply half the total engineering effort or a four-week production launch. |
| 50M+ records | Source count, tables included, expected output grain and who ran the transfer. Three hours refers to downtime. | Say “source records.” Explain the limits of the checks you ran. |
| 50% drop-off reduction | Identify stage, cohort, abandonment window, baseline, dates and whether the figure was 40% or 50%. | Describe the specific reminder mechanism and omit an unverified percentage. |
| ₹2–3 crore incremental volume | How many additional funded loans, average principal, comparison group and other product changes? | Avoid attributing incremental rupees to reminders without a method. |
| ₹30+ crore monthly | Confirm which month, which lenders and whether this was a run rate or realized volume. Earlier figures included first-month and projected amounts. | State realized partner volume for a named period. Do not add reminder-attributed volume to it. |
| Millions of users | Separate users on the platform, eligible accounts, scheduled refreshes, distinct completed refreshes and attempts. | Use platform reach only as context. Do not invent message throughput. |
| 90%, 10+ countries and $2M/year | Define assessment start/end, old and new times, rollout scope and how annual licensing savings were established. | Distinguish team outcome and personal contribution. Identify estimated versus realized savings. |
| 70% fewer incidents | Define incident category, comparison windows, exposure to traffic and actual recovery mechanism. | Narrow to network-related incidents if that was the measured subset. |
| 3+ teams and 100+ teams | Name components adopted by each team. Confirm hackathon placement, number of teams and what you personally built. | Describe only verifiable adoption and competition results. |
| 2,000 students and solver gains | Check cumulative users versus enrollment. Resolve earlier 25%/33% figures against the latest 33%/50% figures. | Keep the numerical method and validation scope even if performance figures must go. |

**Calculations to do aloud**

- A stage drop-off change from 20% to 10% is 10 percentage points, or a 50% relative reduction. Measure the same outcome window in both cohorts.
- At an assumed ₹2.5 lakh average loan, ₹2–3 crore equals about 80–120 additional funded loans. This is a plausibility check. It does not establish causality.
- A 1.33× speedup takes a 100-second run to about 75.2 seconds. A 33% runtime reduction takes it to 67 seconds. Specify which comparison you measured.
- For throughput, give completed business operations per unit time. Retries increase request counts without necessarily increasing completed work.

## Mock interview

Use a 45-minute timer. Answer aloud before opening the corresponding section. A follow-up should force you to explain a trade-off or limit. If you cannot remember a detail, say what you know and where you would verify it.

| Minutes | Interview prompt | Follow-up |
| --- | --- | --- |
| 0–3 | Introduce yourself through one backend problem you owned. | What changed because of your personal work? |
| 3–10 | Draw the Cadence engine and show how two lender flows differ. | A configuration changes while an old workflow replays. What can break? |
| 10–15 | A lender processes a payout and your worker times out. | Which exact mechanism at the partner stops a second payout? |
| 15–21 | Defend the migration and explain one source-to-output mismatch. | The connection dies after 17 batches. What survives and how do you know? |
| 21–26 | Two workers both believe a reminder is due. | A customer completes KYC while the provider call is in flight. |
| 26–30 | The monthly queue backlog doubles while CPU is low. | Which measurement distinguishes a bureau quota from DB pool exhaustion? |
| 30–34 | Trace a Java request to a tenant database. | Show the transaction boundary and one test that catches a leak. |
| 34–38 | A new regulatory rule causes inconsistent outcomes. | Can you reproduce last month's decision and safely roll back? |
| 38–42 | Defend the HydRA performance comparison. | What accuracy did you lose and where would the method fail? |
| 42–45 | Describe a production mistake or design you would change. | Which change would you make first and what would you measure? |

**Score each of the ten answers from 0 to 2.** Give 0 for an unsupported claim or a missing explanation, 1 for a sound general answer, and 2 for a specific example with your contribution, evidence and a limitation. Aim for at least 16/20 on two separate attempts. Repeat any question scoring 0 regardless of the total.

## Final checklist

- [ ] I can draw orchestration, payout recovery, Redis scheduling, the database migration and the refresh pipeline from memory.
- [ ] I can explain one concrete production failure, diagnostic signal, corrective action and remaining risk.
- [ ] Every numerical claim has a unit, source, time period and defensible comparison.
- [ ] For each skill I can name a task I completed, explain one internals question and describe one failure mode. I will remove or qualify skills where I cannot.
- [ ] I can distinguish my own implementation, team work and a design I would propose today.
- [ ] I have rehearsed the mock interview twice and revisited every weak answer.
