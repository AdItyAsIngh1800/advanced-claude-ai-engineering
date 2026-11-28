# Permission and security model

Configuration: `claude_configuration/settings/settings.json` (installed to `.claude/settings.json`).

## How Claude Code decides
- Rules are evaluated **deny → ask → allow**; the first matching tier wins, so a deny can never be overridden by an allow.
- Lists merge across scopes (managed → command line → `.claude/settings.local.json` → `.claude/settings.json` → `~/.claude/settings.json`); for single values the higher scope wins. Managed (organisation) settings cannot be overridden.
- Anything not matched falls back to the session's permission mode (`default` asks for edits and commands).
- Hooks add deterministic checks on top (they can deny/ask/block); they do not replace review.

## Risk tiers

| Tier | Examples | Rule | Where |
|---|---|---|---|
| LOW | read/search files, web search, `git status/diff/log`, `pytest`, `ruff`, evaluation runner, read-only MCP tools | **allow** | `permissions.allow` |
| MEDIUM | edit source (default-mode prompt + hooks), `pip install`, `git add/commit/checkout/merge`, DB queries, Docker build/run, WebFetch, report-writing MCP tool | **ask** | `permissions.ask` + hooks |
| HIGH | `rm`, `git push/rebase/tag/revert`, `curl`/`scp` uploads, `docker push`, cloud CLIs (`gcloud`, `aws`, `az`, `kubectl`), `gh` | **ask — human approval every time** | `permissions.ask` |
| FORBIDDEN | `rm -rf`, force-push, `git reset --hard`, `git clean`, history rewriting, `sudo`, reading `.env` / `~/.ssh` / `~/.aws` / `secrets/` | **deny** | `permissions.deny` |

Notes
- `ask` rules from a project file outrank a personal "don't ask again" `allow` in `settings.local.json`, so HIGH-tier prompts cannot be silently switched off by a local approval.
- Bash rules match command prefixes; they are a guard-rail, not a sandbox. The hooks and the read-only agents add defence in depth.

## Hooks (deterministic guard-rails)
| Workflow | Event | Script | Behaviour |
|---|---|---|---|
| A — before edits | PreToolUse `Edit\|Write` | `hooks/security/pre_edit_guard.py` | blocks edits outside the repo or to secrets/.git; **asks** before overwriting uncommitted work not made in this session; tells Claude which other files are dirty |
| B — after edits | PostToolUse `Edit\|Write` | `hooks/formatting/post_edit_quality.py` | `ruff format` + `ruff check` + related tests; failures fed back to Claude (exit 2) |
| C — before commits | PreToolUse `Bash` if `Bash(git commit *)` | `hooks/security/pre_commit_guard.py` | blocks commits with credentials, secret files or files > 5 MB |
| D — after tasks | Stop | `hooks/testing/session_summary.py` | logs files modified + last checks to `logs/session_log.jsonl`; reminds about docs |

No hook deletes files, pushes, deploys or sends data anywhere. All 15 hook tests: `pytest tests/hooks`.

## Agents (least privilege)
Read-only (no Edit/Write): principal-ai-architect, research-scientist, security-reviewer, independent-code-reviewer.
Writers are limited by their instructions to the files the architect assigns; QA edits tests only.

## MCP server `aiml-tools`
- No shell, no network, no arbitrary paths. Reads limited to `data/ evaluation/ projects/ outputs/ reports/`; the single write tool can only create `reports/<name>.md`.
- Path checks resolve symlinks and reject absolute paths, `..` escapes and null bytes; inputs are validated (types, ranges, regex); files capped at 50 MB.
- Errors are returned to the client as tool errors with a clear reason (never a stack trace).
- Read-only tools are pre-allowed; `generate_project_report` requires approval.

## Data handling
- Public or synthetic data only. Internal/organisational code, data and documents never go into personal Claude accounts or external APIs without explicit authorisation.
- The RAG app runs fully offline by default; the optional LLM generator must only be used with permitted providers and non-confidential documents.
- Secrets live in environment variables; the pre-commit hook and `.gitignore` are the safety net, not the plan.
