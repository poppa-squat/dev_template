---
description: Build a whole docs/plans/ plan on branch plan/NNN with builder and reviewer subagents, then report. Follows docs/build-plan.md.
argument-hint: "<NNN> | <NNN> Q<n>: <answer> | <NNN> merge"
disable-model-invocation: true
---

Build this plan: $ARGUMENTS

The first argument is the plan number, such as `009`. After it may come an
answer to a question from the plan's report (`Q1: <answer>`), or `merge` to
put the finished plan on `main`. Follow `docs/build-plan.md` exactly. It is
the same procedure Cursor agents use, so don't add steps of your own.
