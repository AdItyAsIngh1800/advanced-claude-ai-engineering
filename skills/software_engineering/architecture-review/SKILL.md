---
name: architecture-review
description: Review a system or repository architecture for structure, boundaries, data flow, scalability, reliability, security and maintainability, producing prioritised recommendations. Use when asked to review architecture, assess a design doc, or before a large refactor.
---

# Architecture review

## Purpose
Find structural risks early, while they are cheap to change.

## When to activate
"Review the architecture", "is this design OK?", new project kickoff, before major refactors. Usually run by `principal-ai-architect`.

## Required inputs
- Repository or design doc; requirements (users, load, latency, data sensitivity).

## Procedure
1. Map the system: components, responsibilities, interfaces, data stores, external dependencies (draw a Mermaid diagram).
2. Check boundaries: single responsibility, dependency direction, circular imports, shared mutable state.
3. Data flow: where data enters, is validated, transformed, stored, leaves.
4. Quality attributes: scalability, latency, reliability (failure modes, retries, timeouts), observability (logs, metrics), security (authn/z, secrets, least privilege), reproducibility.
5. Validate structure: `validate_project_structure(profile="level2-repo")` (MCP).
6. Prioritise findings by risk × cost-to-fix.

## Expected output
Diagram, component table, findings (`severity — area — issue — recommendation`), top-3 actions.

## Validation checklist
- [ ] Diagram matches the actual code
- [ ] Every finding points to a file/component
- [ ] Security and failure modes covered
- [ ] Recommendations are proportional (no rewrite for a minor issue)

## Known limitations
- Static review cannot reveal runtime performance; measure under load.
- Requirements gaps can make any design look fine.

## Example
**Input:** review `projects/rag_application`.
**Output (excerpt):** Clean pipeline split (ingest → retrieval → generation → pipeline → api). MEDIUM: index rebuilt at every process start (`lru_cache` in api) — fine for 5 docs, add persistence before >10k chunks. LOW: generator and retriever are swappable via protocols ✓.
