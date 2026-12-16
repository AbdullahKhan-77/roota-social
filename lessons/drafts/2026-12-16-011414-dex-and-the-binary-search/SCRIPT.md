# Dex and the Binary Search
*custom · DSA*

### The problem

**1.** Dex manages an inventory list with one million product IDs.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["products = [1, 3, 5, ...]", "target = 999999", "for p in products:", "  if p == target: return"], "tone": "code"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**2.** Ben is furious because checking the inventory is taking too long.
<sub>cast  {"who": "ben", "at": "door", "pose": "shocked"}</sub>
<sub>walk  {"who": "ben", "to": "center", "face": "dex", "when": "furious"}</sub>
<sub>shot  {"type": "medium", "on": "ben", "move": "push"}</sub>

**3.** Dex's code iterates through every single item until it finds a match.
<sub>screen  {"name": "main", "lines": ["Checking 1...", "Checking 3...", "Checking 5...", "...", "Stuck at index 999,999"], "tone": "error"}</sub>
<sub>shot  {"type": "over", "on": "dex", "when": "code"}</sub>

**4.** It takes nearly a full second just to search for one product at the end of the list.
<sub>pop  {"text": "1,000,000 checks", "tone": "bad", "when": "second"}</sub>

### Why it's slow

**5.** His current method is a linear search, which is inefficient for large datasets.
<sub>clear all {}</sub>
<sub>array a {"values": [1, 2, 3, 4, 5, 6, 7, 8], "label": "IDs"}</sub>
<sub>counter c {"value": 8, "label": "comparisons", "place": "upper", "when": "linear search"}</sub>

**6.** Each step only eliminates one single possibility from the list.
<sub>ptr a {"name": "i", "at": 0, "when": "Each"}</sub>
<sub>ptr a {"name": "i", "at": 1, "when": "one"}</sub>
<sub>ptr a {"name": "i", "at": 2, "when": "possibility"}</sub>

### The idea

**7.** Maya points out that the inventory list is already sorted.
<sub>clear all {}</sub>
<sub>cast  {"who": "maya", "at": "right", "face": "dex"}</sub>
<sub>shot  {"type": "wide", "move": "still"}</sub>
<sub>say  {"who": "maya", "text": "Dex, your list is sorted!", "do": "point", "when": "sorted."}</sub>

**8.** Dex realizes he can jump to the middle of the array to narrow down the search.
<sub>shot  {"type": "close", "on": "dex", "when": "Dex"}</sub>
<sub>say  {"who": "dex", "text": "I can check the middle!", "do": "happy", "when": "middle"}</sub>

### How it works

**9.** If the middle is too high, discard the entire right half and look left.
<sub>clear all {}</sub>
<sub>array a {"values": [10, 20, 30, 40, 50, 60, 70]}</sub>
<sub>mark a {"at": [3], "tone": "focus", "when": "middle"}</sub>
<sub>range a {"from": 4, "to": 6, "label": "discard", "when": "discard"}</sub>

**10.** Repeat the process on the remaining half. This is binary search.
<sub>range a {"from": 0, "to": 2, "label": "search here", "when": "left half"}</sub>

**11.** This cuts the search space in half every time, making it incredibly fast.
<sub>formula f {"text": "log2(1,000,000) ≈ 20", "place": "upper", "when": "cuts"}</sub>

**12.** Instead of a million checks, he now only needs about twenty.
<sub>counter c {"value": 20, "label": "max checks", "tone": "good", "when": "twenty."}</sub>

### The fix

**13.** Dex updates his logic to use the new search pattern.
<sub>clear all {}</sub>
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>shot  {"type": "wide", "move": "still"}</sub>

**14.** The system now responds instantly, even with millions of products.
<sub>screen  {"name": "main", "lines": ["Found in 20 steps!", "Status: OK", "Latency: < 1ms"], "tone": "good"}</sub>
<sub>pop  {"text": "1ms", "tone": "good", "when": "instantly"}</sub>

**15.** Ben is happy, and the customers are no longer complaining.
<sub>cast  {"who": "ben", "at": "center", "pose": "happy"}</sub>
<sub>shot  {"type": "two", "on": "dex", "with": "ben", "move": "still"}</sub>

### The code

**16.** Here is the logic for binary search in Python.
<sub>clear all {}</sub>
```python
def binary_search(arr, target):
  low, high = 0, len(arr) - 1
  while low <= high:
    mid = (low + high) // 2
    if arr[mid] == target: return mid
    elif arr[mid] < target: low = mid + 1
    else: high = mid - 1
```

**17.** Keep track of low and high pointers to narrow the range.
<sub>line code {"line": 2, "when": "low"}</sub>
<sub>line code {"line": 4, "when": "pointers"}</sub>

**18.** The loop terminates when the item is found or the search range vanishes.
<sub>line code {"line": 3, "when": "loop terminates"}</sub>
