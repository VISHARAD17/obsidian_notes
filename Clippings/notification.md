# OneScore notification engine

  
Use these notes to pick the strongest evidence for a resume bullet and prepare for a technical interview. Rough notes are enough. Start with sections 1–4. The rest is optional.

  

Replace the placeholders as you go. Mark estimates with ~ and use “unknown” where needed. Keep examples anonymous and leave out customer data, internal links, and proprietary code.

  

## 1. What problem did you own?

  
You mentioned customers leaving to check bank details during penny drop or waiting until later to take a selfie. What did the team observe, and how did you decide whom to remind?

  

- **Previous behaviour** — What happened when someone left a stage? What was missing from the existing notification system?

- ...

- **Decision** — Why build this capability? What could you reuse, and what did you need to build yourself?

- ...

- **Your contribution** — Which decisions, components, rollout tasks, and production responsibilities were yours? What did teammates or other teams own?

- ...

  

## 2. Walk through one customer's journey

  

Imagine a customer reaches selfie verification at 10 AM and closes the app. Use the actual timing and components where you remember them. A short sequence diagram is welcome.

  

| Moment | What happens in the system? |

| --- | --- |

| Customer reaches the stage | ... |

| A reminder becomes eligible | ... |

| The system schedules and stores it | ... |

| A worker picks it up | ... |

| The system decides whether to send | ... |

| The provider accepts, delivers, or rejects it | ... |

| The customer returns or stays inactive | ... |

  

- What changes if the customer finishes the selfie just before the reminder is due? What if they finish on a different device?

- ...

- Which channels did you use? How did timing, repeat reminders, and stopping rules vary by stage or lender?

- ...

- How did the penny drop flow differ, if at all?

- ...

  

## 3. What did the reported 50% reduction measure?

  

Keep the stages separate unless the original analysis combined them. If all you have is a figure shared by the product team, record that and what they said it covered.

  

| Measure | Penny drop / bank verification | Selfie verification |

| --- | --- | --- |

| What counted as entering the stage? | ... | ... |

| What counted as dropping off, and after how long? | ... | ... |

| Baseline or control drop-off rate | ... | ... |

| After rollout or treatment drop-off rate | ... | ... |

| Number of users or journeys in each group | ... | ... |

| Measurement dates or duration | ... | ... |

| Source of the numbers | ... | ... |

  

For example, a drop from 20% to 10% is a **50% relative reduction** or a **10 percentage point decrease**. Use the original figures if available.

  

- Did the 50% figure apply to one stage, both individually, a combined group, or the best-performing segment?

- ...

- Who was included in the denominator? For example, was it everyone entering the stage, everyone eligible for a reminder, or only customers who received one?

- ...

- How were groups compared? Was there a holdout group, a before-and-after comparison, or another method? What else changed during that period?

- ...

- Did you measure progress beyond the stage, such as completed applications or disbursals? Include only outcomes you tracked.

- ...

  

## 4. What was the hardest engineering decision?

  

Your resume mentions Redis sorted sets, distributed locks, and sliding-window counters. Correct any details that changed. Pick the decision you could best defend in an interview and explain the trade-off.

  

- **Scheduling** — Why Redis sorted sets? What were the member and score? How did workers find and claim due reminders? What alternative did you consider?

- ...

- **Duplicate prevention** — What uniquely identified a reminder? What did the lock protect, for how long, and what prevented a later worker from sending it again?

- ...

- **Rate limiting** — Who or what was limited, over what window? How were concurrent updates handled? What happened to a reminder that exceeded the limit?

- ...

- **Trade-off** — What did your design make easier, and what limitation did you accept?

- ...

  

## 5. Scale and reuse (optional)

  

Use ranges if exact numbers are unavailable. Distinguish notifications scheduled, sent, and confirmed delivered.

  

| Metric | Approximate value and time period |

| --- | --- |

| Reminders scheduled / sent / delivered per day | ... |

| Peak pending reminders or peak send rate | ... |

| Worker instances processing reminders concurrently | ... |

| Typical or worst delay past the scheduled time | ... |

| Stages, lenders, or products using the engine | ... |

  

What would another engineer have to change to add a reminder for a new stage?

  

- ...

  

## 6. Failure handling and production experience (optional)

  

Pick the cases that mattered in your implementation. Distinguish what ran in production from improvements you would make today.

  

- Two workers pick up the same reminder, or a lock expires while a worker is still sending. What happens?

- ...

- A provider accepts a message but the worker crashes before recording success. Can the system tell whether to retry?

- ...

- Redis or a notification provider becomes unavailable. What happens to overdue reminders when service recovers?

- ...

- How did you test and roll out the feature? Which metrics or alerts helped you catch missed, late, or duplicate reminders?

- ...

- Describe one incident, surprising edge case, or change you made after launch. What did you learn?

- ...

  

## 7. Anything the questions missed? (optional)

  

What would you most want another backend engineer to appreciate about this work?

  

- ...