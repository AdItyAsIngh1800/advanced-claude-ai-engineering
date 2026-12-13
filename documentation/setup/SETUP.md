# Reproducible setup (macOS / Linux)

```bash
cd ~/AI_ML_DEC/ADVANCED-CLAUDE-AI-ENGINEERING
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,mcp,api,tracking]"

# 0. Put the CI workflow in place (remote tools cannot write .github/)
mkdir -p .github/workflows && mv ci/ci.yml .github/workflows/ci.yml && rmdir ci

# 1. Install the Claude Code configuration (agents, skills, settings + hooks) into .claude/
bash scripts/install_claude_config.sh

# 2. Verify everything
ruff check . && ruff format --check .
pytest                                   # all tests incl. integration
python evaluation/run_evaluation.py      # full evaluation gate -> OVERALL PASS

# 3. Connect the custom MCP server (local scope: absolute paths stay out of git)
claude mcp add aiml-tools \
  -e AIML_MCP_ROOT="$PWD" -e PYTHONPATH="$PWD" \
  -- "$PWD/.venv/bin/python" -m mcp_servers.aiml_tools.server
claude mcp list                          # aiml-tools should show as connected
```

## Verify inside Claude Code
| Check | How | Expected |
|---|---|---|
| Settings + hooks loaded | `/status`, `/hooks` | Project settings listed; PreToolUse, PostToolUse, Stop hooks |
| Agents | `/agents` | 9 project agents (8 hierarchy + quick-fixer) |
| Commands | type `/` | `/team`, `/commit` and `/pr` listed as project commands |
| Skills | type `/` | the 20 skill names |
| MCP | `/mcp`, then "use inspect_dataset on data/samples/synthetic_customers.csv" | 200 rows, 6 columns |
| Hook A | ask Claude to edit `.env` | blocked by pre_edit_guard |
| Hook B | ask Claude to add an unused import to a .py file | ruff failure fed back, Claude fixes it |
| Hook C | stage a file containing a fake key, ask Claude to commit | commit blocked |

## Optional
- Dense embeddings: `pip install sentence-transformers faiss-cpu` then use `SentenceTransformerEmbedder` / `FaissIndex`.
- MLflow UI: `mlflow ui` → http://127.0.0.1:5000 (runs appear after `python -m evaluation.experiments.run_classification`).
- RAG API: `uvicorn projects.rag_application.api:app --reload` → http://127.0.0.1:8000/docs
- Promptfoo: `npx promptfoo@latest eval -c evaluation/llm/promptfooconfig.yaml` (API must be running).
- Agent Teams (experimental): add `"env": {"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"}` to `.claude/settings.local.json` only for the experiment, then set it back to `"0"`.
