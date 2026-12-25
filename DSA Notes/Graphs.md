## Basics
In problems, graphs are represented by lists of pairs `List<int[]> edges` , where `edges_i = {u,v}` where an edge exists between `u` and `v`.  Graphs can have cycle. Graphs can be connected or disconnected. In a Disconnected graph, connected nodes are collectively referred to as connected component.

![[graph_1|center|500]]

#### DFS
> DFS is way to traverse a graph, where each node is explored till end

```java
void dfs(ArrayList<ArrayList<Integer>> g, List<boolean>visited, int source){
	if(source is not valid) return;
	visited[source]	= true;
	for(int neighbour: g[source]){
		dfs(g, visited, neighbour);
	}
}

void callerFunc(ArrayList<ArrayList<Integer>> g){
	dfs(g, visited, 0)
}

```
#### BFS
>BFS is a traversal algorithm where graph is traversal level by level.

```java
void bfs(ArrayList<ArrayList<Intger>> g, int n){
	Deque<Integer> q = new ArrayDeque<>();
	q.offer(0);
	List<boolean> visited = new boolean[n];
	while(!q.isEmpty()){
		int topEle = q.poll();
		if(!visited[topEle]){
			visited[topEle]	= true;
			System.out.println(topEle);
			for(int neighbour: g[topEle]){
				q.offer(curEle);
			}
		}
	}
}

```

## BFS Patterns
#### 1. Multisource BFS
In this pattern, BFS is done from all node simultaneously. Use this pattern when problems says minimum distance from `x` type node. 

**Pattern:**
1. Identify `x` nodes and them to a queue.
2. for all those nodes start bfs , if reach certain node that would be its minimum distance from `x`.

**Problems**:
- [Min Distance]() : 
- [Rotting Oranges](www.leetcode.com) :  use BFS to rot neighbouring oranges. Perform, multisource BFS for each batch of rotten oranges ( ignore already rot oranges). 
- 
#### 2. State Space BFS
> Type of BFS where each node has an implicit type.

In this pattern, each node in graph has its own state, for example a word, neighbouring nodes differ by a single char. 

**Pattern** :  Build a graph where a node represents a state.  find a neighbour finding mechanism

Example problems:
	- [word ladder](https://leetcode.com/problems/word-ladder/) -- words as nodes
	- [open the lock]()-- lock states as nodes
	- [Snakes and Ladders]() -- board position as nodes

For [word ladder problem](https://leetcode.com/problems/word-ladder/) use patterns as nodes of the graph and neighbours would be the once following that patter. For input:
```cmd
beginWord = "hit";
endWord = "cog";
List<String> wordList = {"hot", "dot", "dog", "lot", "log", "cog"}
```

graph would look like this: ( adj list representation)
```cmd
  *ot → [hot, dot, lot]
  h*t → [hot]
  ho* → [hot]
  d*t → [dot]
  do* → [dot, dog]
  *og → [dog, log, cog]
  d*g → [dog]
  l*t → [lot]
  lo* → [lot, log]
  l*g → [log]
  c*g → [cog]
  co* → [cog]
```

build the graph
