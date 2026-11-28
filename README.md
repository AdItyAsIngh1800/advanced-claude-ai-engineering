# ADVANCED-CLAUDE-AI-ENGINEERING

Level 2 environment for using Claude Code as an engineering system: an 8-agent hierarchy, 20 skills, deterministic hooks, a custom sandboxed MCP server, an evaluation framework with regression gates, experiment tracking, a local RAG application, a bounded AI agent, a research report generator, and CI.

Public and synthetic data only.

## Quick start
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,mcp,api,tracking]"
mkdir -p .github/workflows && mv ci/ci.yml .github/workflows/ci.yml && rmdir ci
bash scripts/install_claude_config.sh     # agents, skills, settings + hooks -> .claude/
pytest && python evaluation/run_evaluation.py
```
Full setup, MCP connection and in-Claude verification: [documentation/setup/SETUP.md](documentation/setup/SETUP.md).

## Try it
```bash
python -m projects.rag_application.pipeline "How do I prevent data leakage?"
python -m projects.rag_application.evaluate
python -m projects.ai_agent.agent "explain BM25 then inspect data/samples/synthetic_customers.csv"
python -m evaluation.experiments.run_classification && mlflow ui
python -m projects.research_report.report projects/research_report/examples/rag_retrieval.yaml
```

## Completion criteria → evidence
| # | Criterion | Evidence | Status |
|---|---|---|---|
| 1 | Functioning multi-agent workflow | `documentation/workflows/multi_agent_workflow.md`; run it in Claude Code | built — run in Claude Code to evidence |
| 2 | Agent hierarchy | `agents/` (8), least-privilege tested in `tests/config` | ✅ |
| 3 | ≥ 3 working skills | 20 in `skills/`, structure tested; use 3 on real tasks in Claude Code | built — run in Claude Code to evidence |
| 4 | ≥ 2 tested hooks | 4 hooks, 15 tests in `tests/hooks` | ✅ |
| 5 | Custom MCP server with tested tools | `mcp_servers/aiml_tools`, unit + protocol + stdio tests in `tests/mcp` | ✅ |
| 6 | Code evaluation framework | `evaluation/run_evaluation.py` (static, deps, tests, ML, RAG) | ✅ |
| 7 | ML experiment tracking | `evaluation/tracking.py` (MLflow + JSONL), `runs.jsonl` | ✅ |
| 8 | Local RAG application | `projects/rag_application`, 17-case regression set | ✅ |
| 9 | CI pipeline running tests | `.github/workflows/ci.yml` | written — push to GitHub to evidence |
| 10 | Technical architecture document | `documentation/architecture/ARCHITECTURE.md` | ✅ |
| 11 | Security and permission model | `claude_configuration/permissions/PERMISSION_MODEL.md` | ✅ |
| 12 | Capstone demonstration | `documentation/capstone/CAPSTONE_PLAN.md` (building blocks done, milestones listed) | in progress |

## Layout
```
agents/                 8 subagent definitions (source of truth)
skills/                 research · machine_learning · generative_ai · software_engineering
claude_configuration/   settings/ (permissions + hooks) · permissions/ · instructions/
hooks/                  security/ formatting/ testing/ (+ hooklib.py)
mcp_servers/aiml_tools/ sandbox.py · tools.py · server.py
evaluation/             tracking · experiments/ · regression/ · test_cases/ · benchmarks/ · llm/
projects/               rag_application/ · ai_agent/ · research_report/
documentation/          architecture/ · setup/ · workflows/ · capstone/
tests/                  hooks · mcp · rag · agent · research · evaluation · config
```
