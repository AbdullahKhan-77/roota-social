# Bad optional access in Stock::reserve()

_pillar: proven-fixes · format: crash_fix_

![](image.jpg)

## LinkedIn

Production crashed at 3 AM. A std::bad_optional_access in Stock::reserve(). The warehouse data was empty because the legacy import skipped it. We are building Roota to sandbox, reproduce, and verify fixes with ASan and UBSan before opening a PR. A human always reviews the code.

Join the waitlist: tryroota.dev

#Cpp #IncidentResponse #SRE

## Instagram

We are building Roota to handle 3 AM crashes. Reproduce, patch, verify, PR.

Join the waitlist, link in bio.

#Roota #Cpp #Debugging #IncidentResponse #SRE

## X

We are building an automated loop to sandbox-reproduce production crashes, verify fixes with sanitizers, and leave a PR for you. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
