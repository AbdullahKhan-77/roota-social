# Dex and the instant range sum
*dsa · Prefix sums turn range queries into O(1)*

### The problem

**1.** Dex is building a dashboard that shows the total sales for any given week.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>
<sub>screen  {"name": "main", "lines": ["daily_sales = [12, 18, 5, 20, 15, ", "def get_total(start, end):", "  sum = 0", "  for i in range(start, end + 1):", "    sum += dai</sub>

**2.** Ben, the product manager, walks in with a huge request.
<sub>cast  {"who": "ben", "at": "door", "pose": "idle"}</sub>
<sub>walk  {"who": "ben", "to": "center", "face": "dex", "when": "walks"}</sub>
<sub>shot  {"type": "two", "on": "dex", "with": "ben"}</sub>

**3.** The dashboard needs to calculate sums for millions of date ranges instantly.
<sub>say  {"who": "ben", "text": "It needs to be instant!", "do": "explain", "when": "instantly."}</sub>
<sub>pop  {"text": "Too slow!", "tone": "bad", "when": "instantly."}</sub>

### Why it's slow

**4.** Dex's current code loops through every single day in the requested range.
<sub>clear all {}</sub>
<sub>array a {"values": [12, 18, 5, 20, 15, 10, 8], "label": "daily sales"}</sub>
<sub>range a {"from": 1, "to": 4, "label": "range: 1..4", "when": "range"}</sub>
<sub>ptr a {"name": "i", "at": 1, "when": "loops"}</sub>
<sub>ptr a {"name": "i", "at": 2, "when": "single"}</sub>
<sub>ptr a {"name": "i", "at": 4, "when": "day"}</sub>

**5.** For a small array, this is fine, but for millions of queries, it hits O(n).
<sub>counter c {"value": 4, "label": "ops", "when": "fine,"}</sub>
<sub>formula f {"text": "Complexity: O(n)", "when": "O(n)"}</sub>

### The idea

**6.** Maya watches Dex struggle and walks over to the whiteboard.
<sub>clear all {}</sub>
<sub>cast  {"who": "maya", "at": "right", "pose": "idle"}</sub>
<sub>walk  {"who": "maya", "to": "board", "face": "dex", "when": "whiteboard."}</sub>
<sub>shot  {"type": "board", "on": "maya"}</sub>

**7.** She suggests pre-calculating the running totals of the sales.
<sub>say  {"who": "maya", "text": "Try prefix sums!", "do": "explain", "when": "suggests"}</sub>

### How it works

**8.** We create a new array where each position stores the sum up to that point.
<sub>clear all {}</sub>
<sub>array a {"values": [12, 18, 5, 20, 15], "label": "original"}</sub>
<sub>array p {"values": [12, 30, 35, 55, 70], "label": "prefix sum"}</sub>
<sub>mark p {"at": [1], "tone": "focus", "when": "sum up"}</sub>

**9.** So index one is twelve plus eighteen, which equals thirty.
<sub>mark p {"at": [0, 1], "tone": "good", "when": "twelve"}</sub>
<sub>set p {"at": 1, "value": "30", "when": "thirty."}</sub>

**10.** Now, to get the sum between index one and four, we use subtraction.
<sub>formula f {"text": "Sum(i, j) = P[j] - P[i-1]", "when": "subtraction."}</sub>

**11.** We take the prefix sum at index four and subtract the value before index one.
<sub>mark p {"at": [4], "tone": "focus", "when": "four"}</sub>
<sub>mark p {"at": [0], "tone": "bad", "when": "one."}</sub>

**12.** Seventy minus twelve equals fifty-eight, the sum from index one to four.
<sub>pop  {"text": "70 - 12 = 58", "tone": "good", "when": "fifty-eight"}</sub>

### The fix

**13.** Dex updates his logic to use the prefix sum array.
<sub>clear all {}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["prefix = [0, 12, 30, 35, 55, 70, 8", "def get_sum(i, j):", "  return prefix[j+1] - prefix[i]"], "tone": "code"}</sub>
<sub>shot  {"type": "over", "on": "dex"}</sub>

**14.** The new query performance is now constant time, or O(1).
<sub>pop  {"text": "O(1) Speed!", "tone": "good", "when": "O(1)."}</sub>

**15.** Ben checks the dashboard and smiles. It is lightning fast.
<sub>cast  {"who": "ben", "at": "desk", "pose": "happy"}</sub>
<sub>shot  {"type": "wide", "move": "pull"}</sub>

### The code

**16.** Pre-computing the prefix sum array takes O(n) once, then queries are free.
```python
prefix = [0] * (len(data) + 1)
for i in range(len(data)):
  prefix[i+1] = prefix[i] + data[i]

def query(i, j):
  return prefix[j+1] - prefix[i]
```
