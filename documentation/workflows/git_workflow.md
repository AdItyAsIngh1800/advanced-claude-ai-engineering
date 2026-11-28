# Git workflow

| Task | Command |
|---|---|
| Feature branch | `git switch -c feature/<short-name>` |
| Commit (Hook C scans it) | `git add -p && git commit -m "Add dense embedder option"` |
| Push branch (asks approval) | `git push -u origin feature/<short-name>` |
| Open PR | `gh pr create --fill` (asks approval) |
| Review locally | `git diff main...feature/<short-name>` |
| Resolve conflict | `git switch feature/x && git merge main` → fix markers → `pytest` → `git add` → `git commit` |
| Undo a merged change safely | `git revert <sha>` (new commit; never rewrites history) |
| Tag a release | `git tag -a v0.2.0 -m "RAG dense embeddings" && git push origin v0.2.0` |
| History | `git log --oneline --graph --decorate -20` |
| Parallel work | `git worktree add ../acae-<task> -b ws/<task>` · `git worktree list` · `git worktree remove ../acae-<task>` |

## Branch protection (configure on GitHub for `main`)
Require a pull request, require the `CI` checks to pass, require branches to be up to date, block force pushes and deletions.

## Never without explicit approval
Force-push, `reset --hard`, `rebase` of shared branches, `filter-branch`, deleting remote branches (`deny`/`ask` rules enforce this).
