---
description: "Commit the current changes on Sonnet (cheaper than the Opus default). Usage: /commit [optional hint for the message]"
argument-hint: "[optional hint for the commit message]"
model: sonnet
effort: low
allowed-tools: Bash(git status *), Bash(git diff *), Bash(git log *), Bash(git add *), Bash(git commit *)
---

Commit the current changes in this repository. Extra hint from me: $ARGUMENTS

1. Run `git status --short` and `git diff` (plus `git diff --cached` if anything is staged). If nothing changed, say so and stop.
2. If the changes are unrelated to each other, propose splitting them into separate commits and ask me first.
3. Stage only the files that belong to this commit, by name (`git add <files>`). Never stage secrets, `.env*`, data files or anything gitignored.
4. Write the message in the style of `git log --oneline -5`: an imperative subject of at most 72 characters, then a short body saying what changed and why if it is not obvious.
5. Run `git commit`. If a pre-commit hook or guard blocks it, report its message and stop; do not work around it.
6. Report the new commit hash and subject.

Never push, amend, rebase, reset, use `--no-verify` or change git config.
