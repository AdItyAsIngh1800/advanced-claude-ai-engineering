# CLAUDE.md — ADVANCED-CLAUDE-AI-ENGINEERING

Level 2 AI/ML engineering environment. Public and synthetic data only — never internal or confidential material.

## Layout
- `agents/` source of truth for the 8 hierarchy subagents + `utility/quick-fixer` (haiku, small mechanical edits, on request only) → installed to `.claude/agents/`
- `commands/` slash commands → installed to `.claude/commands/` (`/team <task>` runs the agent hierarchy below)
- `skills/` 20 skills by category → installed to `.claude/skills/`
- `claude_configuration/` settings (permissions + hooks), permission model, instruction templates
- `hooks/` hook scripts (run from here; settings reference `$CLAUDE_PROJECT_DIR/hooks/...`)
- `mcp_servers/aiml_tools/` custom MCP server (`tools.py` logic, `sandbox.py` access control, `server.py` protocol)
- `evaluation/` tracking, experiments, regression baselines, test cases, evaluation runner
- `projects/rag_application/`, `projects/ai_agent/`, `projects/research_report/`
- `documentation/` architecture, security, setup, workflows, capstone plan
- After editing `agents/`, `skills/`, `commands/` or `claude_configuration/`, run `bash scripts/install_claude_config.sh`.

## Commands
- Setup: `python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev,mcp,api,tracking]"`
- Tests: `pytest` (fast: `pytest -m "not integration"`)
- Lint/format: `ruff check . && ruff format .`
- Full evaluation gate: `python evaluation/run_evaluation.py`
- Experiment: `python -m evaluation.experiments.run_classification`
- RAG: `python -m projects.rag_application.pipeline "question"` · eval: `python -m projects.rag_application.evaluate`
- Agent: `python -m projects.ai_agent.agent "task"`

## Agent hierarchy (mandatory for multi-step work)
principal-ai-architect (plan + file ownership) → specialists (one workstream each, disjoint files, separate worktree when parallel) → independent-code-reviewer → qa-testing-engineer (final validation). security-reviewer for auth, secrets, MCP, external services, deployment.

## Git workflow (every change goes through a PR)
- Never commit to `main`. Work on a branch named `<type>/<short-topic>` (feat, fix, chore, docs, test, refactor).
- If an open PR covers the same topic, keep committing to its branch; otherwise create a new branch and PR.
- `/commit` commits on the topic branch; `/pr` pushes it and opens or updates the PR. No force pushes.
- The human merges on GitHub after CI is green. `hooks/security/pre_git_guard.py` blocks commits on main, pushes to main and force pushes.

## Rules
- Inspect before editing; never edit files owned by another active workstream.
- Change files only with the Edit/Write tools, never with shell redirection, heredocs, `sed -i` or Python scripts that write files — the edit hooks (guard + ruff + related tests) only see Edit/Write.
- Every behaviour change ships with tests; run `pytest` + `ruff check .` before claiming done.
- ML: split first, Pipelines for fitted preprocessing, dummy baseline, CV for selection, test set once, seeds fixed, runs tracked.
- RAG/LLM: answers must cite sources or abstain; regressions checked against `evaluation/regression/baselines.json`.
- Never fabricate papers, metrics or results. Mark illustrative numbers as illustrative.
- High-risk actions (delete, rewrite history, push, deploy, upload, external systems) require explicit human approval.
- Secrets only via environment variables; never read `.env`.
