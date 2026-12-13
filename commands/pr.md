---
description: "Push the current topic branch and open its pull request, or update the open one, on Sonnet. Usage: /pr [optional hint for the title]"
argument-hint: "[optional hint for the PR title]"
model: sonnet
effort: low
allowed-tools: Bash(git status *), Bash(git diff *), Bash(git log *), Bash(git branch *), Bash(git push -u origin *), Bash(gh pr list *), Bash(gh pr view *), Bash(gh pr create *), Bash(gh pr edit *), Bash(ruff check *), Bash(ruff format --check *), Bash(pytest *)
---

Push this branch and open or update its pull request. Extra hint from me: $ARGUMENTS

1. `git branch --show-current`. If it is `main`/`master`, stop and tell me to run `/commit` first (it moves the work to a topic branch).
2. If `git status --short` shows uncommitted changes, stop and tell me to run `/commit` first.
3. Run `ruff check .`, `ruff format --check .` and `pytest -q`. Keep the real result lines for the PR body. If anything fails, report it and stop; do not push.
4. `git push -u origin <current-branch>`. Never push `main`, never use `--force` or `--force-with-lease`.
5. `gh pr list --head <current-branch> --state open`:
   - an open PR exists: update its body with `gh pr edit <number> --body ...`, keeping the first two lines (attribution) and adding the new commits and fresh check results;
   - none exists: `gh pr create --base main --head <current-branch> --assignee @me --title ... --body ...`.
6. The body starts with these two lines, exactly:
   `<!-- claude-projects-attribution: {"github_login":"AdItyAsIngh1800"} -->`
   `_Requested by **Aditya** · [project thread](https://claude.ai/code/project/chan_01KokEw39nrPNh7pYg3NW63a?thread=cmsg_01KokEw39nrPNh7pYg3NW63a7u84S7YbkaPbaUJ3tUnZQ9)_`
   then `## Summary` (why), `## Changes` (one bullet per commit from `git log --oneline main..HEAD`), `## Test results` (the real lines from step 3), `## Checklist` (- [x] tests added/updated, - [x] ruff clean, - [x] no secrets or data files, - [ ] CI green), and ends with `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
7. Report the PR URL and whether it was created or updated.

Never merge, approve, close or delete a PR or branch; merging is mine, on GitHub, after CI is green.
