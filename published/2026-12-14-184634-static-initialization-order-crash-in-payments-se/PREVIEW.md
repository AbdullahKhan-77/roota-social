# Static initialization order crash in payments service

_pillar: why-not-where · format: carousel_

![](slide_01.jpg)
![](slide_02.jpg)
![](slide_03.jpg)
![](slide_04.jpg)
![](slide_05.jpg)

## LinkedIn

A payments service crashes during startup with a SIGSEGV in Registry::add(). The crash trace points to the register function, but the bug is an initialization order issue in plugins.cpp. Roota identifies that g_registry is not constructed yet. It traces the bad value back to the global initializer. Roota shows why, not where.

Join the waitlist: tryroota.dev

#Cpp #CoreDump #RootCause

## Instagram

Roota traces a SIGSEGV in a payments service back to an invalid static initialization order.

Join the waitlist, link in bio.

#Roota #Cpp #Debugging #CoreDump #RootCause

## X

A payments service crashes in Registry::add(). Roota traces the null pointer back to a static initialization failure in plugins.cpp. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
