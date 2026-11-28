# Multi-agent workflow

## Hierarchy
```
principal-ai-architect  (plans, assigns file ownership — read-only)
        │
        ├── data-engineering-specialist   owns data/preprocessing code
        ├── ml-dl-engineer                owns model/training code
        ├── mlops-engineer                owns CI, Docker, tracking config
        └── research-scientist            read-only research
        │
independent-code-reviewer  (read-only, REQUEST CHANGES / APPROVE)
        │
qa-testing-engineer        (edits tests only, final PASS/FAIL)
        │
human                      (merges, approves any high-risk action)

security-reviewer joins whenever auth, secrets, MCP, external services or deployment are touched.
```

## Rules that prevent agents colliding
1. The architect's plan assigns every file to exactly one workstream.
2. Parallel workstreams run in **separate git worktrees** on separate branches.
3. Reviewers and the architect have no Edit/Write tools.
4. Hook A asks before overwriting uncommitted work that the current session did not make.
5. Nothing merges until review + QA pass and the human approves.

## Worktree recipe
```bash
git switch -c feature/add-dense-embedder
git worktree add ../acae-data   -b ws/data-validation
git worktree add ../acae-model  -b ws/dense-embedder
# start a Claude Code session in each worktree for its workstream
git worktree list
# after review + QA, merge each branch via PR, then:
git worktree remove ../acae-data
```

## Subagent workflow (default — cheaper)
Prompt in one session:
```
Use the principal-ai-architect agent to plan "add a dense embedder option to the RAG app with
an evaluation comparing it to TF-IDF". Then delegate each workstream to the agent the plan names,
one at a time. Then run independent-code-reviewer on the diff, then qa-testing-engineer.
Stop and ask me before any high-risk action.
```

## Agent Teams experiment (small, experimental)
Agent Teams are disabled by default and use substantially more tokens (each teammate is a separate Claude instance). Start with review/research, not parallel edits.
1. `.claude/settings.local.json` → `"env": {"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"}`
2. Prompt:
```
Create an agent team to review projects/rag_application. Spawn three teammates using these agent
types: security-reviewer (security), independent-code-reviewer (correctness and complexity),
qa-testing-engineer (missing tests — report only, do not edit). Each reports findings with
severity; then consolidate one prioritised list. No file edits.
```
3. Watch the shared task list (Ctrl+T in in-process mode); message teammates directly if they drift.
4. Record: tokens used, findings unique to each teammate, overlap → decide if teams are worth it vs subagents.
5. Set the variable back to `"0"`.

## Evidence to keep
Architect plan, reviewer verdicts, QA output, `logs/session_log.jsonl` (Hook D), git history of each workstream branch.
