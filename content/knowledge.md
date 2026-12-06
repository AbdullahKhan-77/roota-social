# Roota: what's true (source: Roota Product and Founder Guide, Dec 2026)

The content generator reads this file before every post. Only claims in here may be made.
Edit it when the product changes.

## One line
AI crash debugging for C++ that runs on your servers, uses your own AI, and fixes production crashes overnight.
Website line: "Your code crashed. Here's the fix."

## The four pillars (every post must serve exactly one)
1. WHY, NOT WHERE: register, memory and instruction analysis that names the bad variable and the crash type
   (null dereference, use-after-free, double free, buffer overflow, stack overflow, uninitialized memory,
   data race, assertion/abort). Example output: "config->db was null", not just "crash at line 212".
   It also traces backward to where the bad value was set.
2. YOUR SERVERS: can run fully self-hosted (Docker; Kubernetes for enterprise) and air-gapped with a local model.
   Code never has to leave the company.
3. YOUR AI: plug in the model the team already trusts (Azure OpenAI, AWS Bedrock, Google Vertex, Anthropic,
   OpenAI-compatible, or local via Ollama/vLLM). Roota sends only a compact evidence packet, not the whole repo,
   so fixes use far fewer tokens. No AI markup; token count and cost shown per analysis.
4. PROVEN FIXES: Roota reproduces the crash in a sandbox, applies the fix, replays the original crash, runs the
   test suite and sanitizers (ASan, UBSan, TSan for threading bugs). Only patches that pass open a PR with an
   evidence report. A human always reviews and merges.

## Night Guard (the long-term product; say "we're building", never "available now")
A 24-hour loop: Detect -> Protect (safe rollback / feature flag / known-good restart, only under rules the team
writes) -> Reproduce -> Diagnose -> Fix (customer's model) -> Verify -> Hand off (PR + evidence) -> Morning brief.
Promise: when production crashes at night, the team wakes up to a tested fix, not an alert storm.
Safety: analysis-only by default; each automation step is switched on by the team; sandboxes have no prod data
or secrets unless granted; every automatic action is logged and can be undone; daily cap on automatic actions.

## Why C++ crashes are hard (education material)
- In C++ a crash is often a raw signal (SIGSEGV, access violation) with memory addresses.
- The line that crashed is often not the line with the bug: a pointer was freed or corrupted thousands of
  instructions earlier.
- Release builds are optimized and stripped: functions inlined, variables gone.
- Many crashes only happen on customer machines, under load, or in rare thread timings: can't reproduce locally.
- Engineers who can read a minidump are scarce; their time goes to firefighting instead of building.

## How it works (pipeline)
App crashes -> SDK writes minidump (Crashpad/Breakpad or Roota's handler) -> symbolication (PDB, DWARF, inline
frames) -> forensics (faulting instruction, registers -> source variable, crash class, backward data flow)
-> evidence packet -> customer's model -> report (+ Night Guard: sandbox rebuild, replay, patch, verify, PR).
Works alongside existing tools: import crashes from Sentry and BugSplat; keep your current monitoring.

## Who it's for
C++ game studios (engine/Unreal crashes on player machines), code-cannot-leave teams (fintech, trading, telecom,
banking, defense), C++ infrastructure (databases, streaming, robotics, embedded), software houses.

## Planned pricing (not live yet; only mention if the post is about pricing, and say "planned")
Free $0 (forensics + 25 AI analyses/month with your own key). Team $99/mo flat for up to 10 users.
Business $499/mo (Night Guard features on roadmap, self-hosted Docker). Enterprise from $12,000/yr (air-gapped).
Flat team price, not per developer. No AI markup.

## Stage (be honest)
Roota is NOT live yet. Only the waitlist is open, at tryroota.dev. Nobody can use the product today.
The core "why it crashed" engine is the MVP being built; Night Guard features are on the roadmap. Founder Abdullah is talking to C++ teams and looking for
design partners (free for 3 months in exchange for real crashes and feedback).

## NEVER say (wrong pitch / unnecessary arguments)
- "We find the exact line" or "pinpoints the line" as the selling point (every tool does this on its free tier).
- "Like Sentry but cheaper" / "Sentry alternative" / anything attacking or mocking a competitor.
- "C++ because few developers use it" or that C++ is dying/niche.
- Rust as a focus (Rust is a later add-on for unsafe/FFI code only).
- Invented statistics, customer names, testimonials, benchmarks or percentages.
- That Night Guard, auto-rollback, bisect or verified PRs are available today.
- That Roota merges code or acts in production without the team's rules and approval.
- That anyone can sign up, start free, try Roota or use it today. It is pre-launch: waitlist only.
- Hype words: revolutionary, game-changer, 10x, magic, "AI will replace engineers".
