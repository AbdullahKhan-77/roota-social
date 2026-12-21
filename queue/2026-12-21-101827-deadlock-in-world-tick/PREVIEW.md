# Deadlock in World::tick()

_pillar: cpp-crash-education · format: hook_

![](image.jpg)

## LinkedIn

The watchdog kills the game server after 30 seconds of silence. The stack trace points to World::tick(). It looks like an infinite loop. It is a deadlock. Physics::step() locks the physics mutex then the world mutex. World::tick() locks the world then the physics. The threads are stuck in a circular wait. Roota traces the mutex acquisition order to find the conflict.

Join the waitlist: tryroota.dev

#Cpp #LowLevel #CodingTips

## Instagram

The stack trace points to World::tick() but it is a deadlock. Roota traces the mutex acquisition order to find the conflict.

Join the waitlist, link in bio.

#Roota #Cpp #Debugging #LowLevel #CodingTips

## X

The watchdog killed the game server after 30 seconds. The stack trace points to World::tick(), but the bug is a deadlock in Physics::step(). Roota traces the mutex order to find the conflict. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
