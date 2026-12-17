---
description: Review a finished build against its plan. Flags misses and unplanned changes, records deviations. Follows docs/review-plan.md.
argument-hint: "<plan path or NNN> [task number] [base ref, default plan/NNN or main]"
---

Review the build against the plan: $ARGUMENTS

The first argument is the plan (a path, or its number such as `003`); a
whole number after it is the one task to review; the last argument, if
given, is the base git ref (default `plan/NNN` if it exists, else `main`).
Follow `docs/review-plan.md` exactly, by hand unless the orchestrator asked
for automatic mode. It is the same procedure Cursor agents use, so don't add
steps of your own.
