# SIGABRT in File::~File() during stack unwinding

_pillar: proven-fixes · format: crash_fix_

![](image.jpg)

## LinkedIn

Production crash at 3 AM. A backup-agent service dies with SIGABRT in File::~File().

Roota reproduces the crash in a sandbox. It finds the destructor throws because close() fails on a full disk while another exception is in flight.

Roota verifies the patch by replaying the crash and running ASan and UBSan. It prepares a PR for review. A human engineer merges the fix in the morning.

Roota Night Guard is in development.

Join the waitlist: tryroota.dev

#Cpp #SoftwareReliability #IncidentResponse

## Instagram

Roota catches a backup-agent crash. It reproduces the environment, verifies the fix, and prepares a PR for a human to review.

Join the waitlist, link in bio.

#Roota #Cpp #Debugging #SoftwareReliability #IncidentResponse

## X

Production crashes at 3 AM. Roota reproduces the failure, verifies the fix with sanitizers, and prepares a PR for a human to review. Night Guard is in development. Join the waitlist: tryroota.dev

---
Edit `post.json` to change anything, then run `python -m roota_social rerender queue/<this-folder>`.
