# Capstone — AI Research & Document Intelligence Platform

Goal: accept public papers/technical documents → extract → embed → retrieve → summarise → compare → structured reports with citations → evaluate quality → track experiments.

## What already exists in this repo (reusable building blocks)
| Capability | Status | Where |
|---|---|---|
| Ingest .md/.txt/.pdf | ✅ (PDF via pypdf, untested on real papers yet) | `projects/rag_application/ingest.py` |
| Chunking, hybrid retrieval, reranking | ✅ tested | `retrieval.py` |
| Grounded answers with citations + abstention | ✅ tested | `generation.py`, `pipeline.py` |
| HTTP API | ✅ (tests run where FastAPI is installed) | `api.py` |
| Structured multi-paper report with verified references | ✅ tested | `projects/research_report/` |
| Answer-quality evaluation + regression gate | ✅ tested | `evaluate.py`, `evaluation/` |
| Experiment tracking | ✅ tested | `evaluation/tracking.py` |
| Tool-using agent | ✅ tested | `projects/ai_agent/` |
| CI | ✅ written, runs on first push | `.github/workflows/ci.yml` |

## Still to build (milestones)
| # | Milestone | Done when |
|---|---|---|
| 1 | Paper ingestion: 10–20 public arXiv PDFs into `data/papers/` (gitignored), section-aware PDF chunking | ingestion test on 3 real PDFs; chunk sections match paper headings |
| 2 | Dense embeddings + persisted FAISS index | `embedding-evaluation` shows gain over TF-IDF on a 30-question paper QA set |
| 3 | LLM summariser + comparison (permitted provider) with citation-required prompt | faithfulness ≥ 0.9 and abstention correct on must-abstain cases |
| 4 | `/summarise`, `/compare`, `/report` endpoints feeding `research_report` | API tests + one generated report checked by hand |
| 5 | Track each pipeline config as an experiment (chunk size, k, embedder, model) | MLflow comparison of ≥ 4 configs |
| 6 | Dockerfile + compose; CI builds image | `docker run` serves `/health`; CI green |
| 7 | Demo: architecture diagram, setup guide, 5-minute recorded walkthrough | demo script in `documentation/capstone/` |

Run every milestone through the agent hierarchy: architect plan → specialists in worktrees → review → QA → human merge.
