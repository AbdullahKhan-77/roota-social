# Dex and the Web API
*backend · What a REST API actually is*

### The problem

**1.** Dex is building a dashboard that needs data from his company's order server.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>rack  {"state": "ok", "unit": 1}</sub>
<sub>label  {"on": "rack", "text": "Order Data"}</sub>
<sub>shot  {"type": "wide"}</sub>

**2.** He tries to copy-paste the whole database file directly into his frontend code.
<sub>screen  {"name": "main", "lines": ["const db = require('./orders.db');", "console.log(db.getAll());"], "tone": "code"}</sub>
<sub>shot  {"type": "over", "on": "dex"}</sub>

**3.** Suddenly, his browser crashes and the computer fans start screaming.
<sub>screen  {"name": "main", "lines": ["FATAL ERROR: Heap out of memory", "File size: 50 GB"], "tone": "error"}</sub>
<sub>act  {"who": "dex", "do": "shocked"}</sub>

**4.** Ben walks in, looking at the crashing dashboard with a heavy sigh.
<sub>cast  {"who": "ben", "at": "door"}</sub>
<sub>walk  {"who": "ben", "to": "center"}</sub>
<sub>shot  {"type": "two", "on": "dex", "with": "ben"}</sub>

**5.** The browser is overloaded because you are trying to parse the entire database at once.
<sub>say  {"who": "ben", "text": "Stop trying to load 50GB into the client!", "do": "facepalm"}</sub>

### Why it breaks

**6.** Directly reading a database file from the client is a security risk and technically impossible for a browser.
<sub>clear all {}</sub>
<sub>flow f1 {"nodes": [{"label": "Browser", "icon": "laptop"}, {"label": "Database", "icon": "db"}], "dir": "right"}</sub>

**7.** The browser should ask a server for specific pieces of information instead.
<sub>packet f1 {"from": 0, "to": 1, "label": "Give me everything", "tone": "bad"}</sub>

### The idea

**8.** Maya points to the whiteboard where she draws a bridge between them.
<sub>clear all {}</sub>
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "maya", "at": "board2", "pose": "point"}</sub>
<sub>shot  {"type": "board"}</sub>

**9.** She says, you need an API, an Application Programming Interface.
<sub>say  {"who": "maya", "text": "Use a REST API to mediate the request.", "do": "explain"}</sub>

**10.** It acts as a waiter, taking requests and bringing back only what's ordered.
<sub>screen  {"name": "board", "lines": ["API = Waiter", "Client -> HTTP Request -> Server", "Server -> JSON Response -> Client"], "tone": "board"}</sub>

### How it works

**11.** REST uses standard methods like GET to fetch data without overwhelming the client.
<sub>clear all {}</sub>
<sub>flow f2 {"nodes": [{"label": "Browser", "icon": "laptop"}, {"label": "REST API", "icon": "cloud"}, {"label": "Database", "icon": "db"}], "dir": "right"}</sub>

**12.** Dex sends a GET request for one specific order ID.
<sub>packet f2 {"from": 0, "to": 1, "label": "GET /orders/101"}</sub>

**13.** The API queries the database, retrieves just that record, and serializes it.
<sub>packet f2 {"from": 1, "to": 2, "label": "SELECT * WHERE ID=101"}</sub>
<sub>packet f2 {"from": 2, "to": 1, "label": "Row Data"}</sub>

**14.** The response is returned as a lightweight format called JSON.
<sub>packet f2 {"from": 1, "to": 0, "label": "{ \"id\": 101, \"item\": \"Laptop\" }", "tone": "good"}</sub>

### The fix

**15.** Dex updates his code to call the API endpoint instead of the raw file.
<sub>clear all {}</sub>
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["fetch('/api/orders/101')", ".then(res => res.json())", ".then(data => console.log(data));"], "tone": "code"}</sub>

**16.** The dashboard loads instantly now, and the server handles requests gracefully.
<sub>act  {"who": "dex", "do": "happy"}</sub>
<sub>rack  {"state": "ok", "unit": 1}</sub>
<sub>pop  {"text": "Success!", "tone": "good"}</sub>

**17.** REST APIs keep the client and server decoupled and scalable.
<sub>shot  {"type": "wide"}</sub>
