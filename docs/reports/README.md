# Reports

A report is what a `/build-plan` run tells you: what it built, what it fixed
without asking, what it needs you to decide, and what it proposes. You read it
in the chat: the run's last message is the report, and the same text is saved
here as `NNN-short-name.md` (the plan's file name), on the plan branch
`plan/NNN` until `/build-plan NNN merge` puts it on `main`.

- A plan with more than 6 tasks gets a short report (Status `halfway`) once
  half its tasks are ticked; every plan gets a full report at the end.
- The orchestrator (`docs/build-plan.md`) writes every section from the
  builders' and reviewers' replies. Reviewers (`docs/review-plan.md`,
  automatic mode) write only under "Task reviews".
- Questions are numbered Q1, Q2…; answer one in a new chat with
  `/build-plan NNN Q1: <answer>`. Proposed fixes are numbered P1, P2…; nothing
  proposed is built until you turn the ones you approve into a fix plan with
  `/new-plan fix from report NNN: P1, P3`.
- New reports copy `_template.md`, which lists the sections.
