# Static initialization crash in payments service

_pillar: why-not-where · format: carousel_

![](slide_01.jpg)
![](slide_02.jpg)
![](slide_03.jpg)
![](slide_04.jpg)
![](slide_05.jpg)

## LinkedIn

The crash log points to Registry::add. The real bug is in plugins.cpp. A global variable is trying to register before the object exists. You get a SIGSEGV because the pointer is null during startup. We are building Roota to trace the data flow back to the real point of failure. I am looking for design partners to test this.

Join the waitlist: tryroota.dev

#Debugging #CrashAnalysis #SoftwareEngineering

## Instagram

Debugging a crash before main starts. The stack trace is a symptom, not the cause.

Join the waitlist, link in bio.

#Roota #Debugging #Cpp #CrashAnalysis #SoftwareEngineering

## X

Production crash in Registry::add, but the bug is a hidden static initialization order issue. We are building Roota to trace the bad pointer back to the source. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
