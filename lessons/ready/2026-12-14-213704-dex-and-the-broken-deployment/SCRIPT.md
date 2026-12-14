# Dex and the broken deployment
*custom · devops*

### The problem

**1.** Dex is trying to push his new order feature to production. He expects a quick update, but things are not going as planned.
<sub>scene  {"set": "office"}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>shot  {"type": "wide", "move": "push"}</sub>

**2.** Ben walks in, looking stressed. The server crashes every time Dex tries to deploy, resulting in downtime for the users.
<sub>cast  {"who": "ben", "at": "door"}</sub>
<sub>walk  {"who": "ben", "to": "center"}</sub>
<sub>say  {"who": "ben", "text": "The site is down again, Dex!", "do": "explain"}</sub>

**3.** Dex checks his terminal. He was manually SSH-ing into the server and running commands, but he forgot to stop the database before copying files.
<sub>shot  {"type": "over", "on": "dex"}</sub>
<sub>screen  {"name": "main", "lines": ["ssh user@prod-server", "cp app.py /var/www/app/", "Error: Database locked", "500 Internal Server Error"], "tone": "error"}</sub>

**4.** He has to manually copy files, stop processes, and restart services every single time. It is repetitive and error-prone.
<sub>pop  {"text": "Manual Deploy Failed", "tone": "bad"}</sub>
<sub>act  {"who": "dex", "do": "facepalm"}</sub>

### Why

**5.** Human error is inevitable when processes rely on manual steps. DevOps aims to change this by automating the workflow.
<sub>clear all {}</sub>
<sub>flow f {"nodes": [{"label": "Code", "icon": "code"}, {"label": "Manual Steps", "icon": "gear"}, {"label": "Server", "icon": "server"}], "dir": "right"}</sub>

**6.** DevOps introduces a CI/CD pipeline, which connects these steps into a single, repeatable sequence.
<sub>mark f {"at": [1], "tone": "focus"}</sub>

### The idea

**7.** Maya stops by. She suggests they move to a CI/CD pipeline—Continuous Integration and Continuous Deployment.
<sub>clear all {}</sub>
<sub>cast  {"who": "maya", "at": "right", "pose": "explain"}</sub>
<sub>shot  {"type": "two", "on": "dex", "with": "maya"}</sub>

**8.** It tests and deploys the code automatically whenever he pushes to the repository, removing the guesswork.
<sub>say  {"who": "maya", "text": "The pipeline handles the heavy lifting.", "do": "point"}</sub>

### How it works

**9.** First, the code is pushed to Git. Second, the pipeline runs automated tests to ensure nothing is broken.
<sub>clear all {}</sub>
<sub>flow f {"nodes": [{"label": "Git Push", "icon": "cloud"}, {"label": "Test", "icon": "shield"}, {"label": "Deploy", "icon": "server"}], "dir": "right"}</sub>

**10.** Third, it only deploys to production if every single test passes. This keeps the site stable.
<sub>mark f {"at": [2], "tone": "good"}</sub>

### The fix

**11.** Dex writes a YAML configuration file to define his pipeline steps. He commits it to the repository.
<sub>clear all {}</sub>
<sub>cast  {"who": "dex", "at": "desk", "pose": "type"}</sub>
<sub>screen  {"name": "main", "lines": ["name: CI/CD Pipeline", "on: push", "jobs:", "  test: run-tests.sh", "  deploy: deploy.sh"], "tone": "code"}</sub>

**12.** He pushes the code. The tests pass, and the app deploys successfully. No manual errors, no downtime.
<sub>pop  {"text": "Deploy Success", "tone": "good"}</sub>

**13.** Ben is happy because the site stays online. Dex is finally done with manual deployments.
<sub>cast  {"who": "ben", "at": "center", "pose": "happy"}</sub>

### The code

**14.** This YAML file tells the system exactly what to execute, replacing hours of manual work with one automated command.
<sub>clear all {}</sub>
```yaml
jobs:
  test:
    run: pytest
  deploy:
    run: ./deploy_script.sh
```
