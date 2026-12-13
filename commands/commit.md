---
description: "Commit the current changes on a topic branch, on Sonnet (cheaper than the Opus default). Usage: /commit [optional hint for the message]"
argument-hint: "[optional hint for the commit message]"
model: sonnet
effort: low
allowed-tools: Bash(git status *), Bash(git diff *), Bash(git log *), Bash(git add *), Bash(git commit *), Bash(git branch *), Bash(git switch *), Bash(gh pr list *)
---

Commit the current changes in this repository. Extra hint from me: $ARGUMENTS

1. Run `git status --short` and `git diff` (plus `git diff --cached` if anything is staged). If nothing changed, say so and stop.
2. If the changes are unrelated to each other, propose splitting them into separate commits and ask me first.
3. Never commit on `main`/`master`. Run `git branch --show-current`. If it is main/master:
   - if `gh pr list --author @me --state open` shows an open PR on the same topic, `git switch <its branch>` (uncommitted changes come along) and commit there;
   - otherwise `git switch -c <type>/<short-topic>` (type: feat, fix, chore, docs, test, refactor).
   If `git switch` refuses because of conflicting changes, report it and stop.
4. Stage only the files that belong to this commit, by name (`git add <files>`). Never stage secrets, `.env*`, data files or anything gitignored.
5. Write the message in the style of `git log --oneline -5`: an imperative subject of at most 72 characters, then a short body saying what changed and why if it is not obvious.
6. Run `git commit`. If a pre-commit hook or guard blocks it, report its message and stop; do not work around it.
7. Report the branch, the new commit hash and subject, and that `/pr` pushes it and opens or updates the PR.

Never push, amend, rebase, reset, merge, use `--no-verify` or change git config.
