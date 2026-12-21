# Dex and the instant order lookup
*dsa · Hash maps, buckets and collisions*

### The problem

**1.** Dex is building a database for his shop's inventory tracking system.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["find(itemId):", "  for item in database:", "    if item.id == target:", "      return item"], "tone": "code"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**2.** Ben, his boss, walks in looking worried about the system's performance.
<sub>cast  {"who": "ben", "at": "door"}</sub>
<sub>walk  {"who": "ben", "to": "center", "face": "dex", "when": "walks"}</sub>
<sub>shot  {"type": "two", "on": "dex", "with": "ben"}</sub>

**3.** Customers report that retrieving a single item takes way too long.
<sub>say  {"who": "ben", "text": "Searching is dragging, Dex!", "do": "explain", "when": "report"}</sub>

**4.** Dex runs a test on the search function and stares at the screen.
<sub>screen  {"name": "main", "lines": ["Scanning 500,000 items...", "Time: 4.8 seconds", "Result: Item found"], "tone": "error"}</sub>
<sub>pop  {"text": "4.8 seconds", "tone": "bad", "when": "stares"}</sub>

### Why

**5.** His loop checks every single entry until it finally hits the match.
<sub>clear all {}</sub>
<sub>array a {"values": [101, 204, 399, 412, 505], "label": "items"}</sub>
<sub>ptr a {"name": "i", "at": 0, "when": "every"}</sub>
<sub>ptr a {"name": "i", "at": 4, "when": "match."}</sub>

**6.** With half a million items, the computer performs half a million operations.
<sub>counter c {"value": 500000, "label": "operations", "when": "half"}</sub>

### The idea

**7.** Dex calls Maya over to his desk to look at the code.
<sub>clear all {}</sub>
<sub>cast  {"who": "maya", "at": "left", "face": "dex"}</sub>
<sub>walk  {"who": "maya", "to": "left", "face": "dex", "when": "calls"}</sub>

**8.** She suggests he uses a hash map for constant time lookups.
<sub>say  {"who": "maya", "text": "Why not use a hash map?", "do": "explain", "when": "suggests"}</sub>

**9.** Dex is confused about how a simple table solves his search speed.
<sub>act  {"who": "dex", "do": "think"}</sub>
<sub>shot  {"type": "close", "on": "dex"}</sub>

### How it works

**10.** Maya explains that a hash function turns any ID into a bucket index.
<sub>clear all {}</sub>
<sub>card k {"title": "hash(ID)", "text": "ID % 10", "icon": "hash"}</sub>
<sub>table m {"title": "buckets", "cols": ["Index", "Data"], "rows": [["0", ""], ["1", ""], ["2", ""], ["3", ""]]}</sub>
<sub>shot  {"type": "board", "move": "still"}</sub>

**11.** If he has ID 412, the function places it directly into bucket two.
<sub>set m {"row": 2, "col": 1, "value": "ID 412", "tone": "good", "when": "places"}</sub>

**12.** But what if two different IDs map to the exact same bucket index?
<sub>set m {"row": 2, "col": 1, "value": "ID 412, ID 522", "tone": "focus", "when": "what"}</sub>

**13.** That is called a collision, so we store them in a small list.
<sub>pop  {"text": "Collision!", "tone": "bad", "when": "collision"}</sub>

### The fix

**14.** Dex updates his logic to pre-calculate the hash map once.
<sub>clear all {}</sub>
<sub>screen  {"name": "main", "lines": ["map = {id: item}", "def find(id):", "  return map[hash(id)]"], "tone": "code"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>

**15.** Now, the computer jumps straight to the bucket instead of scanning.
<sub>pop  {"text": "0.001 seconds", "tone": "good", "when": "jumps"}</sub>

**16.** Ben returns, seeing the speed improvement is immediate.
<sub>walk  {"who": "ben", "to": "center", "face": "dex"}</sub>
<sub>say  {"who": "ben", "text": "That is lightning fast!", "do": "happy", "when": "returns"}</sub>

### The code

**17.** In Python, a dictionary is already a built-in hash map implementation.
<sub>clear all {}</sub>
```python
# Hash map lookup
inventory = {412: 'Widget'}
item = inventory.get(412)
print(item)
```

**18.** The get method handles the hashing and collision logic for you.
<sub>line c {"line": 3, "when": "get"}</sub>
