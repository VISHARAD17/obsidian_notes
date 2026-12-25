#!/usr/bin/env python3
"""
Script to reduce DSA Questions from 298 to 200 problems
Keeps main problems and moves removed ones to Extra Practice sections
"""

# Problems to KEEP (200 total)
keep_problems = {
    # Arrays (40 -> 23)
    1,3,4,5,6,7,8,12,15,16,17,22,24,26,27,28,29,30,31,36,38,39,40,
    # Strings (18 -> 12)
    41,42,43,45,46,49,50,51,54,55,56,58,
    # Hashing (11 -> 8)
    59,60,61,62,63,67,68,69,
    # Binary Search (19 -> 12)
    70,71,72,74,75,76,77,78,80,81,82,83,
    # Linked Lists (14 -> 10)
    89,90,91,93,94,95,96,97,98,100,
    # Stacks (15 -> 11)
    103,104,106,107,108,110,112,113,114,115,117,
    # Queues (4 -> 3)
    118,119,121,
    # Trees (29 -> 18)
    122,123,124,127,128,130,131,132,140,141,142,143,144,146,147,148,150,236,
    # Tries (6 -> 5)
    151,152,153,155,156,
    # Heaps (10 -> 6)
    157,158,160,162,165,166,
    # Graph DFS (11 -> 8)
    167,168,170,172,173,174,175,176,
    # Graph BFS (7 -> 5)
    178,179,181,182,184,
    # Topological Sort (4 -> 3)
    185,186,187,
    # Union Find (5 -> 4)
    189,190,191,192,
    # Shortest Path (8 -> 6)
    194,195,196,198,199,201,
    # DP 1D (17 -> 10)
    202,203,204,205,207,209,210,214,216,218,
    # DP 2D (10 -> 7)
    219,221,222,223,225,227,228,
    # DP Intervals (3 -> 2)
    230,231,
    # DP Knapsack (4 -> 3)
    232,233,234,
    # DP Trees (3 -> 2) - note 236 already in Trees section
    237,
    # Intervals & Greedy (14 -> 8)
    239,240,241,244,249,250,251,252,
    # Backtracking (11 -> 8)
    253,254,255,257,259,260,261,263,
    # Bit Manipulation (6 -> 5)
    264,266,267,268,269,
    # Math (10 -> 7)
    270,272,273,274,276,277,279,
    # Advanced DS (3 -> 2)
    280,281,
    # Design (3 -> 3)
    283,284,285,
    # Number Theory (5 -> 4)
    286,287,288,289,
    # Game Theory (5 -> 3)
    291,293,294,
    # Concurrency (4 -> 3)
    296,298,299,
}

print(f"Total problems to keep: {len(keep_problems)}")
print("Problems marked for keeping")
