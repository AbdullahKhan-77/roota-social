# Dex and the container confusion
*devops · Containers vs virtual machines*

### The problem

**1.** Dex is trying to deploy his new app to the company server.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["deploy_app.sh", "installing dependencies...", "error: python 3.9 conflict", "system broken"], "tone": "error"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**2.** Ben walks in, clearly frustrated by the downtime.
<sub>cast  {"who": "ben", "at": "door"}</sub>
<sub>walk  {"who": "ben", "to": "center"}</sub>
<sub>shot  {"type": "two", "on": "dex", "with": "ben"}</sub>

**3.** The server is a mess of conflicting versions and broken packages.
<sub>say  {"who": "ben", "text": "Why is the site down again?", "do": "explain", "when": "Ben"}</sub>
<sub>shot  {"type": "close", "on": "dex", "do": "facepalm"}</sub>

**4.** Dex sighs, knowing he needs an isolated environment for his code.
<sub>say  {"who": "dex", "text": "Everything is tangled up.", "do": "shrug"}</sub>

### Why it's broken

**5.** Dex tries a virtual machine, but it feels like using a cannon to kill a fly.
<sub>clear all {}</sub>
<sub>flow vm {"nodes": [{"label": "Guest OS", "icon": "server"}, {"label": "Hardware", "icon": "cpu"}], "dir": "down"}</sub>
<sub>shot  {"type": "board", "move": "still"}</sub>

**6.** A virtual machine runs an entire guest operating system on top of yours.
<sub>pop  {"text": "Heavy!", "tone": "bad", "when": "machine"}</sub>

**7.** It consumes massive memory and takes minutes just to boot up.
<sub>formula f {"text": "2GB RAM + 5min boot", "place": "upper"}</sub>

### The idea

**8.** Maya enters and notices Dex struggling with the slow VM.
<sub>clear all {}</sub>
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "maya", "at": "right"}</sub>
<sub>shot  {"type": "wide", "move": "still"}</sub>

**9.** She suggests he tries containers instead of heavy virtual machines.
<sub>say  {"who": "maya", "text": "Try a container, Dex.", "do": "point", "when": "containers"}</sub>

### How it works

**10.** Unlike a VM, a container shares the host system kernel.
<sub>clear all {}</sub>
<sub>flow c {"nodes": [{"label": "App", "icon": "box"}, {"label": "Host Kernel", "icon": "cpu"}], "dir": "down"}</sub>

**11.** It packages only the app and its libraries, keeping it super lightweight.
<sub>icons p {"items": [{"icon": "box", "label": "App"}, {"icon": "file", "label": "Libs"}]}</sub>
<sub>pop  {"text": "No guest OS!", "tone": "good", "when": "lightweight"}</sub>

**12.** Because it uses the host kernel, it starts in milliseconds, not minutes.
<sub>counter c {"value": 500, "label": "milliseconds", "place": "upper"}</sub>

**13.** It provides isolation without the overhead of a full virtual machine.
<sub>formula f {"text": "Isolation + Speed", "place": "upper"}</sub>

### The fix

**14.** Dex swaps the VM for a Docker container configuration.
<sub>clear all {}</sub>
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>shot  {"type": "screen", "move": "still"}</sub>

**15.** The app deploys instantly without conflicting with other system files.
<sub>screen  {"name": "main", "lines": ["docker-compose up", "Building image...", "Container started!", "App running at port 80"], "tone": "good"}</sub>

**16.** Ben returns, checks the monitor, and gives a thumbs up.
<sub>cast  {"who": "ben", "at": "right"}</sub>
<sub>walk  {"who": "ben", "to": "desk"}</sub>
<sub>say  {"who": "ben", "text": "Much better!", "do": "happy"}</sub>

### The code

**17.** Here is the simple file Dex used to define his container.
<sub>clear all {}</sub>
```docker
FROM python:3.9-slim
WORKDIR /app
COPY . .
RUN pip install -r req.txt
CMD ["python", "app.py"]
```

**18.** It defines the base image, installs requirements, and runs his script.
<sub>line code {"line": 1, "note": "Base OS layer"}</sub>
<sub>line code {"line": 4, "note": "App dependencies"}</sub>
<sub>line code {"line": 5, "note": "Start command"}</sub>
