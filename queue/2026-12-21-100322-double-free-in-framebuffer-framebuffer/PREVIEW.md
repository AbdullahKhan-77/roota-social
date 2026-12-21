# Double free in FrameBuffer::~FrameBuffer()

_pillar: cpp-crash-education · format: hook_

![](image.jpg)

## LinkedIn

The crash log points to FrameBuffer::~FrameBuffer().
It reports a SIGABRT from a double free.
The signal occurs at the destructor, but the bug exists in Encoder::submit().
A buffer was copied by value instead of by reference.
Roota traces the bad value back to the source assignment.

Join the waitlist: tryroota.dev

#Cpp #Programming #SystemsProgramming

## Instagram

A crash at the destructor is often a ghost. Roota traces the data flow to find the real error.

Join the waitlist, link in bio.

#Roota #Cpp #Debugging #Programming #SystemsProgramming

## X

A crash at FrameBuffer::~FrameBuffer() is rarely the fault of the destructor. Roota traces the data flow to identify the root cause. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
