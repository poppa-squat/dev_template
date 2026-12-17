---
description: Build one task of a docs/plans/ plan, check it, and commit it. Follows docs/build-task.md.
argument-hint: "<plan path or NNN> <task number>"
disable-model-invocation: true
---

Build this plan task: $ARGUMENTS

The first argument is the plan (a path, or its number such as `003`), the
second the task number. The task builds into `plan/NNN` if that branch
exists, else `main`. Follow `docs/build-task.md` exactly. It is the same
procedure Cursor agents use, so don't add steps of your own.
