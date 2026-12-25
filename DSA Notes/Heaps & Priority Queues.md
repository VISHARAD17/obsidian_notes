### Basics
Heap is a queue with priority. `MinHeap` gives lowest element the highest priority, if removed heap efficiently re-arranges itself so that next smallest element is in the front.
```java
// Min-heap (default)
PriorityQueue<Integer> minHeap = new PriorityQueue<>();

// Max-heap
PriorityQueue<Integer> maxHeap = new PriorityQueue<>(Collections.reverseOrder());
// OR
PriorityQueue<Integer> maxHeap = new PriorityQueue<>((a, b) -> b - a);
```

| Method                    | Description             | Time     |
| ------------------------- | ----------------------- | -------- |
| `offer(val)` / `add(val)` | Insert                  | O(log n) |
| `poll()`                  | Remove & return min/max | O(log n) |
| `peek()`                  | View min/max            | O(1)     |
| `remove(val)`             | Remove specific element | O(n)     |
| `contains(val)`           | Check existence         | O(n)     |
| `size()`                  | Size                    | O(1)     |
```java
// Custom comparator — sort by second element of int[]
PriorityQueue<int[]> pq = new PriorityQueue<>((a, b) -> a[1] - b[1]);
pq.offer(new int[]{1, 5});
pq.offer(new int[]{2, 3});
pq.poll(); // {2, 3} (smallest second element)

// Heapify from collection — O(n)
PriorityQueue<Integer> pq = new PriorityQueue<>(Arrays.asList(5, 2, 8, 1));
```

## Questions and Patterns

1. Something 

Get a resolution and then paste it somewhere else.
```java
// 1.get
List<Integer> list = new ArrayList<>();
// 2.add
list.add()
```


