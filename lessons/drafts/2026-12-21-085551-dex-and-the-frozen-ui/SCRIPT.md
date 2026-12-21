# Dex and the frozen UI
*systems · Processes vs threads*

### The problem

**1.** Dex is building a heavy data processor for Ben's analytics dashboard.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["process_data()", "  for i in range(1000):", "    render_frame(i)", "    calculate_heavy_math()"], "tone": "code"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**2.** He runs the app, but the interface immediately freezes solid.
<sub>shot  {"type": "medium", "on": "dex"}</sub>
<sub>pop  {"text": "Not Responding", "tone": "bad", "when": "freezes"}</sub>

**3.** Ben walks over and taps the screen, looking impatient.
<sub>cast  {"who": "ben", "at": "door", "face": "dex"}</sub>
<sub>walk  {"who": "ben", "to": "center", "face": "dex", "when": "over"}</sub>
<sub>say  {"who": "ben", "text": "It's stuck again, Dex!", "do": "explain", "when": "impatient"}</sub>

**4.** Dex realizes the math task is blocking the UI from updating.
<sub>shot  {"type": "over", "on": "dex"}</sub>
<sub>screen  {"name": "main", "lines": ["UI Thread", "    |", "    x-- Blocked by Math", "    |", "    Render Loop"], "tone": "error"}</sub>

### Why it's slow

**5.** A process is a heavy container with its own private memory and resources.
<sub>clear all {}</sub>
<sub>memory mem {"stack": [{"name": "Process", "value": "ID: 402"}], "heap": [{"id": "h1", "label": "Mem Segment", "value": "1GB"}]}</sub>
<sub>shot  {"type": "wide", "move": "still"}</sub>

**6.** If you do everything in one thread, long tasks halt the whole thing.
<sub>stack s {"kind": "stack", "items": ["Main Thread"]}</sub>
<sub>shot  {"type": "medium", "on": "dex"}</sub>

### The idea

**7.** Maya watches from the next desk and suggests a change.
<sub>clear all {}</sub>
<sub>cast  {"who": "maya", "at": "right", "face": "dex"}</sub>
<sub>shot  {"type": "wide"}</sub>

**8.** She says, keep the UI in one thread and move the math to another.
<sub>say  {"who": "maya", "text": "Threads share memory!", "do": "explain", "when": "another"}</sub>

### How it works

**9.** Processes are isolated, but threads are lightweight workers living inside a process.
<sub>clear all {}</sub>
<sub>memory mem {"stack": [{"name": "Thread 1 (UI)", "value": "Fast"}, {"name": "Thread 2 (Math)", "value": "Heavy"}], "heap": [{"id": "h1", "label": "Shared Memory", "value": </sub>
<sub>shot  {"type": "wide"}</sub>

**10.** Because threads share memory, they can cooperate without heavy copying.
<sub>packet  {"from": "mem", "to": "mem", "label": "data"}</sub>
<sub>shot  {"type": "close", "on": "mem"}</sub>

**11.** If the math thread hangs, the UI thread keeps running perfectly fine.
<sub>set mem {"stack": [{"name": "UI Thread", "value": "60 FPS"}, {"name": "Math Thread", "value": "Busy"}]}</sub>
<sub>shot  {"type": "wide"}</sub>

**12.** Processes are like separate houses, while threads are rooms in one home.
<sub>pop  {"text": "Process = House", "tone": "info", "when": "houses"}</sub>
<sub>pop  {"text": "Thread = Room", "tone": "focus", "when": "rooms"}</sub>

### The fix

**13.** Dex rewrites his logic to spin up a background worker thread.
<sub>clear all {}</sub>
<sub>screen  {"name": "main", "lines": ["import threading", "t = threading.Thread", "t.start()", "run_ui_loop()"], "tone": "code"}</sub>
<sub>shot  {"type": "over", "on": "dex"}</sub>

**14.** Now the math runs in the background while the UI stays responsive.
<sub>pop  {"text": "UI: 60 FPS", "tone": "good", "when": "responsive"}</sub>

**15.** Ben tests it and finally gives a thumbs up.
<sub>cast  {"who": "ben", "at": "center"}</sub>
<sub>act  {"who": "ben", "do": "happy", "when": "thumbs up"}</sub>

### The code

**16.** Here is how simple Python threading looks in practice.
<sub>clear all {}</sub>
```python
import threading
def math():
  # heavy lifting
worker = threading.Thread(target=math)
worker.start()
```
<sub>shot  {"type": "screen"}</sub>

**17.** The key is start, which tells the OS to manage the execution.
<sub>line c {"line": 4, "note": "spawns new thread"}</sub>
