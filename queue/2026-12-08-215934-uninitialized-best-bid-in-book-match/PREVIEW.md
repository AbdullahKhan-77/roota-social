# Uninitialized best_bid_ in Book::match()

_pillar: why-not-where · format: crash_fix_

![](image.jpg)

## LinkedIn

Production crashed in Book::match().

The stack trace shows a SIGSEGV. Debug builds were clean, but release builds failed due to stack garbage.

The fix was in the Book class constructor, not the match logic.

Roota tracks the bad value back to where it was set.

Join the waitlist: tryroota.dev

#Cpp #CoreDump #RootCause

## Instagram

Debugging a SIGSEGV in Book::match(). The fix is in the constructor, not the match function. Roota handles the forensics.

Join the waitlist, link in bio.

#Roota #Cpp #Debugging #CoreDump #RootCause

## X

Production crashes in Book::match() are often caused by uninitialized members. We track the bad value back to the constructor. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
