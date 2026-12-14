# Memory leaks from shared_ptr cycles

_pillar: cpp-crash-education · format: carousel_

![](slide_01.jpg)
![](slide_02.jpg)
![](slide_03.jpg)
![](slide_04.jpg)
![](slide_05.jpg)

## LinkedIn

A websocket-hub service dies from an OOM kill after six hours. It is not a classic leak. It is a shared_ptr cycle between Room and Member objects. The crash site is a symptom, not the cause. Roota traces backward from the failed cleanup to the specific association logic that created the cycle.

Join the waitlist: tryroota.dev

#Debugging #CodingTips #CppDeveloper

## Instagram

When shared pointers hold each other, memory never clears. Roota tracks the cycle to the source.

Join the waitlist, link in bio.

#Roota #Debugging #Cpp #CodingTips #CppDeveloper

## X

A websocket-hub service dies from an OOM kill. It is a shared_ptr cycle. The crash isn't the bug; the link created hours earlier is. Roota traces backward to find it. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
