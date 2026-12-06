# Forensics: Crash vs Root Cause

_pillar: why-not-where · format: crash_fix_

![](image.jpg)

## LinkedIn

The crash happened in ConnectionPool::acquire(). That is useless information. The real issue was in Config::init(). A pointer was never initialized because the function returned early. Roota traces the data flow to tell you why the state is corrupt. We are building this to show you the cause, not just the crash.

Join the waitlist: tryroota.dev

#Cpp #RootCause #Programming

## Instagram

Your crash happened in pool.cpp:212. The bug was in config.cpp:88. Roota traces the data flow to show you why it happened.

Join the waitlist, link in bio.

#Roota #Cpp #Debugging #RootCause #Programming

## X

Your crash happened in pool.cpp:212. The bug was in config.cpp:88. Roota traces the data flow to show you why it happened. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
