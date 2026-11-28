---
name: dependency-audit
description: Audit Python dependencies for known vulnerabilities, conflicts, unpinned or unused packages, licences and supply-chain risk. Use when adding a package, before release, or when asked to check dependencies or security of requirements.
---

# Dependency audit

## Purpose
Keep the dependency tree minimal, consistent and free of known vulnerabilities.

## When to activate
Adding/upgrading a package, pre-release, CI failure on `pip check`, security review.

## Required inputs
- `pyproject.toml` / `requirements*.txt`, the active virtual environment.

## Procedure
1. Inventory: declared vs installed (`pip list --format=freeze`).
2. Consistency: `python -m pip check`.
3. Vulnerabilities: `pip-audit` (install in the venv; ask before installing).
4. Unused/undeclared: grep imports vs declared deps; optional extras for heavy packages (`[api]`, `[tracking]`).
5. Pinning: libraries use compatible ranges; applications/CI use a lock file.
6. Licences: flag copyleft licences for review.
7. Supply chain: typosquat-looking names, unmaintained packages (last release > 2 years), install-time scripts.
Shortcut: `python evaluation/run_evaluation.py` runs the `deps` stage.

## Expected output
Table: package | declared | installed | issue | action; vulnerability list with fixed versions; recommended changes.

## Validation checklist
- [ ] `pip check` and `pip-audit` output included (or reason skipped)
- [ ] Every declared dep is used
- [ ] Heavy optional deps behind extras
- [ ] No package installed without approval

## Known limitations
- Vulnerability databases lag disclosure; zero findings ≠ secure.
- Transitive dependencies may pull vulnerable versions.

## Example
**Input:** this repo.
**Output (excerpt):** core deps only numpy, scikit-learn, pyyaml, pydantic; `mcp`, `fastapi`, `mlflow` correctly optional; `pypdf` imported lazily in `ingest.py` but undeclared → add to an `[ingest]` extra.
