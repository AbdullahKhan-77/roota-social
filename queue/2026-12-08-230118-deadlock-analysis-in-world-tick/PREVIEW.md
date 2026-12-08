# Deadlock analysis in World::tick()

_pillar: cpp-crash-education · format: carousel_

![](slide_01.jpg)
![](slide_02.jpg)
![](slide_03.jpg)
![](slide_04.jpg)
![](slide_05.jpg)

## LinkedIn

Production crashes are rarely caused by the line in the stack trace. The watchdog aborts World::tick(), but the bug sits in Physics::step(). A lock order inversion between mutexes causes the deadlock. Roota traces the logic back to the improper acquisition order.

Join the waitlist: tryroota.dev

#Debugging #SystemsProgramming #LowLevel

## Instagram

Roota identifies lock order inversions in production by tracing the crash back to the improper mutex acquisition.

Join the waitlist, link in bio.

#Roota #Debugging #Cpp #SystemsProgramming #LowLevel

## X

A crash at World::tick() is often a symptom of an improper lock order in Physics::step(). Roota traces the signal back to the root cause. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
