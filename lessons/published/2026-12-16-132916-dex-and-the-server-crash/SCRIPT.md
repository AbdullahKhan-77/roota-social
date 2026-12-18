# Dex and the server crash
*design · Horizontal vs vertical scaling*

### The problem

**1.** Dex manages a flash sale backend that typically handles two hundred requests per second. Everything is humming along until a massive surge hits.
<sub>scene  {"set": "serverroom"}</sub>
<sub>cast  {"who": "dex", "at": "rack", "pose": "type"}</sub>
<sub>rack  {"state": "ok", "unit": 1}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**2.** Suddenly, traffic spikes to five thousand requests per second. The CPU hits one hundred percent, and the application stops responding entirely.
<sub>rack  {"state": "error", "unit": 1, "when": "spikes"}</sub>
<sub>pop  {"text": "CPU overload", "tone": "bad", "when": "spikes"}</sub>
<sub>shot  {"type": "close", "on": "dex", "when": "spikes"}</sub>

**3.** Ben rushes into the server room, looking panicked as the error logs scroll by.
<sub>cast  {"who": "ben", "at": "door"}</sub>
<sub>walk  {"who": "ben", "to": "center", "face": "dex", "when": "rushes"}</sub>

**4.** The site is down and customers are flooding the support queues.
<sub>say  {"who": "ben", "text": "Fix this now!", "do": "explain", "when": "site"}</sub>

### Why it fails

**5.** Dex attempts vertical scaling by upgrading his single server instance. He thinks adding more RAM and CPU cores will solve the bottleneck.
<sub>clear all {}</sub>
<sub>icons p {"items": [{"icon": "server", "label": "1 CPU"}]}</sub>
<sub>shot  {"type": "wide", "move": "still"}</sub>

**6.** He moves to a larger machine, but the performance gains are marginal and the cost is immense.
<sub>icons p {"items": [{"icon": "server", "label": "8 CPUs"}]}</sub>
<sub>pop  {"text": "Still bottlenecked", "tone": "bad", "when": "enough"}</sub>

**7.** Vertical scaling hits a physical limit, known as a hard ceiling, and eventually becomes cost-prohibitive for high-traffic apps.
<sub>formula f {"text": "Max capacity reached", "place": "upper", "when": "physical"}</sub>

### The idea

**8.** Maya enters the room, checks the monitoring dashboard, and points to the rack.
<sub>clear all {}</sub>
<sub>scene  {"set": "serverroom"}</sub>
<sub>cast  {"who": "dex", "at": "rack"}</sub>
<sub>cast  {"who": "maya", "at": "left"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**9.** She suggests horizontal scaling instead to spread the load.
<sub>look  {"who": "dex", "at": "maya"}</sub>
<sub>say  {"who": "maya", "text": "Add more servers instead.", "do": "point", "when": "instead."}</sub>

### How it works

**10.** Horizontal scaling adds more machines to a cluster to share the workload.
<sub>clear all {}</sub>
<sub>icons p {"items": [{"icon": "server", "label": "S1"}, {"icon": "server", "label": "S2"}, {"icon": "server", "label": "S3"}]}</sub>
<sub>flow fl {"nodes": [{"label": "Load Balancer", "icon": "gear"}, {"label": "Servers", "icon": "server"}], "dir": "down"}</sub>

**11.** A load balancer acts as a traffic cop, distributing incoming requests across the new server pool.
<sub>packet fl {"from": 0, "to": 1, "label": "Req 1"}</sub>
<sub>packet fl {"from": 0, "to": 1, "label": "Req 2", "when": "across"}</sub>

**12.** If traffic grows further, we just spin up another instance in the group.
<sub>icons p {"items": [{"icon": "server", "label": "S1"}, {"icon": "server", "label": "S2"}, {"icon": "server", "label": "S3"}, {"icon": "server", "label": "S4"}]}</sub>
<sub>pop  {"text": "Scalable", "tone": "good", "when": "group."}</sub>

### The fix

**13.** Dex deploys four smaller, efficient servers. The traffic is balanced, and the site remains stable.
<sub>clear all {}</sub>
<sub>scene  {"set": "serverroom"}</sub>
<sub>cast  {"who": "dex", "at": "rack"}</sub>
<sub>rack  {"state": "ok", "unit": 4}</sub>
<sub>shot  {"type": "wide", "move": "still"}</sub>

**14.** Horizontal scaling scales out, while vertical scaling scales up. This is the foundation of high-availability architecture.
<sub>formula f {"text": "Horizontal = Scale Out", "place": "upper", "when": "scales out"}</sub>
