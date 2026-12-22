# Dex and the Mystery Method Name
*swe · {'Clean code': 'naming things well'}*

### The problem

**1.** Dex is refactoring a legacy service that calculates user discounts. He finds this function buried deep in the codebase.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["def f1(d):", "  x = d * 0.1", "  return x"], "tone": "code"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**2.** The code works, but Ben stops by during the review process and looks confused.
<sub>cast  {"who": "ben", "at": "door"}</sub>
<sub>shot  {"type": "medium", "on": "ben", "move": "push"}</sub>
<sub>walk  {"who": "ben", "to": "center", "face": "dex", "when": "Ben"}</sub>

**3.** He has no idea what 'f1' or 'd' actually represent in this business context.
<sub>shot  {"type": "over", "on": "dex", "when": "he"}</sub>
<sub>say  {"who": "ben", "text": "What is f1? And why is d a float?", "do": "explain", "when": "no idea"}</sub>

**4.** Dex shrugs, but realizes the code is impossible to maintain for new team members.
<sub>shot  {"type": "close", "on": "dex"}</sub>
<sub>act  {"who": "dex", "do": "shrug"}</sub>
<sub>pop  {"text": "Unreadable", "tone": "bad", "when": "impossible"}</sub>

### Why naming matters

**5.** Poor names force developers to stop reading the logic and start digging through the implementation just to guess the intent.
<sub>clear all {}</sub>
```python
def f1(d):
  return d * 0.1
```
<sub>shot  {"type": "screen", "move": "still"}</sub>

**6.** A good name should act as documentation, telling you the 'why' before you even see the 'how'.
<sub>line code {"line": 1, "note": "What does this mean?"}</sub>

### The idea

**7.** Maya stops by to help with the cleanup.
<sub>clear all {}</sub>
<sub>cast  {"who": "maya", "at": "right"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**8.** She suggests using descriptive, intent-revealing names to replace the cryptic abbreviations.
<sub>say  {"who": "maya", "text": "Name it for the intention, not just the math.", "do": "explain", "when": "suggests"}</sub>

**9.** Dex starts renaming the function to reflect the specific discount logic.
<sub>shot  {"type": "medium", "on": "dex", "move": "push"}</sub>
<sub>act  {"who": "dex", "do": "type"}</sub>

### How it works

**10.** First, he identifies that the input is a price and the factor is a ten percent discount.
<sub>clear all {}</sub>
```python
def f1(d):
  # returns 10% off
  return d * 0.1
```
<sub>shot  {"type": "screen", "move": "still"}</sub>

**11.** Then, he refactors it to use a clear verb-noun pair: calculatediscount.
<sub>line code {"line": 1, "note": "Change to calculate_discount(price)"}</sub>

**12.** Now, the name acts as built-in documentation for the entire team to see.
<sub>clear all {}</sub>
```python
def calculate_discount(price):
  return price * 0.10
```
<sub>shot  {"type": "screen", "move": "still"}</sub>

### The fix

**13.** Ben returns, glances at the new code, and finally understands the logic immediately.
<sub>clear all {}</sub>
<sub>cast  {"who": "ben", "at": "center"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "happy"}</sub>
<sub>shot  {"type": "wide", "move": "still"}</sub>
<sub>say  {"who": "ben", "text": "Ah, much better! That makes sense now.", "do": "happy", "when": "understands"}</sub>

**14.** Naming is a small change with a massive impact on long-term readability. Names are code.
<sub>shot  {"type": "medium", "on": "dex", "move": "push"}</sub>
<sub>say  {"who": "dex", "text": "Code is read more often than written.", "do": "explain", "when": "readability"}</sub>
