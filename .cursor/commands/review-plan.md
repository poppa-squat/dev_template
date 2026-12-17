# Review a build against its plan

Review the plan named after this command: first the plan (a path, or its
number such as `003`), then optionally the one task to review, then
optionally the base git ref (default `plan/NNN` if it exists, else `main`).
Example: `/review-plan 003 1`.

Follow `docs/review-plan.md` exactly, by hand unless the orchestrator asked
for automatic mode. It is the same procedure Claude Code agents use, so don't
add steps of your own.
