# Technical architecture

## 1. System overview

```mermaid
flowchart TB
    subgraph CC["Claude Code session"]
        A[principal-ai-architect<br/>plan + file ownership] --> S1[data-engineering-specialist]
        A --> S2[ml-dl-engineer]
        A --> S3[mlops-engineer]
        A --> S4[research-scientist]
        S1 & S2 & S3 --> R[independent-code-reviewer]
        R --> Q[qa-testing-engineer<br/>final validation]
        SEC[security-reviewer] -.-> R
        H[[Hooks A–D]] -. guard every edit / commit / stop .- CC
        SK[(20 skills)] -. loaded on demand .- CC
    end
    CC -- MCP stdio --> M[aiml-tools MCP server<br/>sandboxed, 5 tools]
    M --> D[(data/ evaluation/ outputs/ reports/)]
    CC --> P1[RAG application]
    CC --> P2[AI agent]
    CC --> P3[Research report generator]
    P2 --> P1
    P2 --> M
    EV[Evaluation framework<br/>static · deps · tests · ML · RAG] --> P1
    EV --> X[Experiment tracking<br/>MLflow + JSONL]
    CI[GitHub Actions] --> EV
```

## 2. Components

| Component | Path | Responsibility | Key decision |
|---|---|---|---|
| Agents | `agents/` | 8-role hierarchy | Reviewers/architect read-only; one owner per file |
| Skills | `skills/` | 20 reusable procedures | Each has inputs, procedure, output, checklist, limits, example |
| Settings | `claude_configuration/settings/` | Permissions by risk + hook wiring | deny → ask → allow; HIGH always asks |
| Hooks | `hooks/` | Deterministic guard-rails | stdlib only; exit 2 blocks; never deletes/pushes/uploads |
| MCP server | `mcp_servers/aiml_tools/` | Dataset/metrics/experiment/structure/report tools | Logic separate from protocol; allow-listed sandbox |
| Tracking | `evaluation/tracking.py` | Record params/metrics/tags | MLflow if installed, always mirrored to JSONL |
| Evaluation | `evaluation/run_evaluation.py` | One go/no-go command | A crashing stage counts as a failure |
| Regression | `evaluation/regression/baselines.json`, `evaluation/test_cases/` | Previous vs current performance | Tolerance per suite; known failures documented |
| RAG | `projects/rag_application/` | Grounded QA with citations | Offline default; abstains below evidence threshold |
| Agent | `projects/ai_agent/` | Bounded tool-using agent | Risk-tiered tools, approval callback, limits, trace |
| Research report | `projects/research_report/` | Reports from verified sources | Verification separate from AI summaries |
| CI | `.github/workflows/ci.yml` | Format, lint, unit, integration, eval gates | Matrix 3.11/3.12; reports uploaded as artifacts |

## 3. RAG pipeline

```mermaid
flowchart LR
    D[Documents .md/.txt/.pdf] --> I[Ingestion<br/>metadata, doc ids]
    I --> C[Heading-aware chunking<br/>160 words, 30 overlap]
    C --> E[Embeddings<br/>TF-IDF 1-2gram · optional MiniLM]
    E --> V[(Vector index<br/>NumPy cosine · optional FAISS)]
    Q[Question] --> HR
    V --> HR[Hybrid retrieval<br/>dense + BM25 → RRF]
    C --> B[BM25] --> HR
    HR --> RR[Reranker<br/>IDF-weighted term coverage]
    RR -->|coverage ≥ 0.5| G[Generator<br/>extractive · optional Claude]
    RR -->|coverage < 0.5| AB[Abstain:<br/>insufficient evidence]
    G --> A[Answer + citations]
```

Measured (17 regression cases, extractive generator): recall@4 1.0 · MRR 0.9615 · keyword accuracy 0.9167 · abstention accuracy 0.9412 · faithfulness 1.0 · p50 < 2 ms. Known failure: vocabulary mismatch ("calculated") → planned fix: dense embeddings.

## 4. Agent execution

```mermaid
sequenceDiagram
    participant U as User
    participant P as Planner
    participant A as Agent
    participant T as Tool registry
    U->>A: task
    A->>P: plan(task)
    P-->>A: steps + unplanned parts
    loop each step (≤ max_steps, ≤ time budget)
        A->>T: lookup tool, check risk
        alt HIGH risk
            A->>U: approval request (default deny)
        end
        A->>T: validated input → run
        T-->>A: result (checked)
        A->>A: append to JSONL trace
    end
    A-->>U: report: completed / failed / denied / unplanned
```

## 5. Multi-agent workflow
See `documentation/workflows/multi_agent_workflow.md`: architect plan with file ownership → specialists in separate git worktrees → independent review → QA validation → human merges.

## 6. Quality gates
`pytest` (hooks, MCP unit/protocol/stdio, RAG, agent, research, evaluation, config) → `run_evaluation.py` (static, deps, tests, ML regression vs baseline, RAG regression vs baseline) → CI on every push/PR.

## 7. Scaling path
| Limit today | When it matters | Next step |
|---|---|---|
| Index rebuilt per process | > ~10k chunks | persist FAISS index + metadata; rebuild on corpus hash change |
| Lexical-first retrieval | paraphrased questions | add local dense embedder; re-run `embedding-evaluation` |
| Rule-based planner | open-ended tasks | LLM planner behind the same validation/permission layer |
| JSONL experiment log | many users/runs | MLflow tracking server + model registry |
