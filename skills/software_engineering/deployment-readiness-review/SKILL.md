---
name: deployment-readiness-review
description: Assess whether an ML service is ready to deploy — reproducibility, tests, evaluation gates, packaging, configuration, security, monitoring and rollback. Use before any deployment, demo hand-off or "is this production-ready?" question. Never deploys.
---

# Deployment readiness review

## Purpose
A go/no-go checklist with evidence, so deployment decisions are not based on optimism.

## When to activate
"Can we deploy?", "production-ready?", before a demo hand-off. Run by `mlops-engineer` + `security-reviewer`.

## Required inputs
- Repository, target environment, SLOs (latency, availability), data sensitivity.

## Procedure
1. Reproducibility: pinned deps/lock file, seeds, data and model versions recorded, one-command build.
2. Quality gates: `python evaluation/run_evaluation.py` passes (static, deps, tests, ML/RAG regression).
3. Packaging: Dockerfile (slim, non-root, healthcheck), image builds locally.
4. Configuration: all settings via env vars; no secrets in image or repo.
5. Security: `security-reviewer` findings resolved; auth and rate limiting on public endpoints.
6. Observability: structured logs, latency/error metrics, model/prediction drift monitoring plan.
7. Rollback: previous version tagged; rollback steps written and tested.
8. Decision: GO / GO-WITH-CONDITIONS / NO-GO.

## Expected output
Checklist table (item | evidence | status), blockers, conditions, decision. Deployment commands for the human to run — never executed by Claude.

## Validation checklist
- [ ] Evidence (command output, file path) for every "pass"
- [ ] Evaluation gate run in this session
- [ ] Rollback plan exists
- [ ] Human approval explicitly required for deployment

## Known limitations
- Staging behaviour can differ from production; canary releases reduce risk.
- Checklists cannot catch unknown unknowns.

## Example
**Input:** RAG API for a local demo.
**Output (excerpt):** evaluation gate PASS ✓; Dockerfile — missing ✗; auth — none (OK for localhost only); decision: GO for local demo, NO-GO for any shared deployment until auth + Docker + monitoring exist.
