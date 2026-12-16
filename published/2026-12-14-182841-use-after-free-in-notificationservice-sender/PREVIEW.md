# Use-after-free in NotificationService::Sender

_pillar: why-not-where · format: crash_fix_

![](image.jpg)

## LinkedIn

Production reports a SIGSEGV in Sender::run().
The crash occurs when a detached thread accesses an object that was deleted.
Roota traces the lifecycle mismatch back to Service::shutdown().

Join the waitlist: tryroota.dev

#Debugging #RootCause #Programming

## Instagram

Roota catches a use-after-free crash by linking the SIGSEGV to an early object deletion.

Join the waitlist, link in bio.

#Roota #Debugging #Cpp #RootCause #Programming

## X

A detached thread triggers a SIGSEGV after its parent object is destroyed. Roota traces the root cause to a race in Service::shutdown. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
