---
description: "Run the project agent hierarchy on a task (architect -> specialists -> reviewer -> QA). Usage: /team <task description>"
argument-hint: <task description>
---

Run this project's agent hierarchy (see CLAUDE.md) on this task:

$ARGUMENTS

You (the main agent) only coordinate. You do not plan, edit code or review it yourself.

1. **Plan.** Invoke `principal-ai-architect` with the task and any relevant context from this conversation. Wait for its work plan table.
2. **Check the plan.** If it lists open questions for the human, or any row is marked HUMAN APPROVAL, ask me before continuing. Otherwise proceed.
3. **Build.** For each workstream row, in dependency order, invoke the agent named in its `Agent` column. Pass it the full work plan verbatim, its own row, and the original task. Tell it:
   - edit only the files its row owns, and only with the Edit/Write tools (no shell writes);
   - run `ruff check .` and `pytest` and report the real output;
   - if the plan is wrong, incomplete or conflicts with the code, stop and reply `NEEDS REPLAN: <reason>` instead of improvising.
   Rows touching auth, secrets, external services, MCP servers or deployment also go to `security-reviewer`.
4. **Review.** Invoke `independent-code-reviewer` on the resulting diff. On REQUEST CHANGES, send the blocker/major findings back to the owning specialist.
5. **Validate.** Invoke `qa-testing-engineer` for final validation. On FAIL, send the failures back to the owning specialist, then review and validate again.
6. **Loop limits.** `NEEDS REPLAN` goes back to `principal-ai-architect` for a revised plan. Repeat at most 3 rounds in total; if still not done, stop and summarise what is blocking.
7. **Report.** Short summary: what changed, files touched, reviewer verdict, QA verdict with the commands run, and anything left open.

Rules: never commit, push or delete files unless I ask; no two agents edit the same file; never mark the task done without a QA PASS.
