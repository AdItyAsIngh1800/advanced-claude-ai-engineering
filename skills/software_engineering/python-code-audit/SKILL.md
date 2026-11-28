---
name: python-code-audit
description: Audit Python code for correctness, typing, error handling, logging, performance, security and test coverage against production standards. Use when asked to audit, review or harden Python modules, or before merging significant changes.
---

# Python code audit

## Purpose
Deep, systematic review of Python code with concrete, verifiable fixes.

## When to activate
"Audit this module", "is this production-ready?", before merge. Run by `independent-code-reviewer`.

## Required inputs
- Files or diff; how the code is used; Python version.

## Procedure
1. Run tools first: `ruff check .`, `ruff format --check .`, `pytest -q` (and `mypy` if configured).
2. Read for correctness: edge cases (empty, None, unicode, huge input), off-by-one, mutable defaults, float comparison, timezone-naive datetimes.
3. Errors: specific exceptions, no bare `except`, no swallowed errors, clear messages.
4. Types/docs: type hints on public APIs, docstrings with Args/Returns/Raises.
5. Logging: `logging` not `print` in libraries; no secrets logged.
6. Performance: vectorise NumPy/pandas; avoid repeated I/O and quadratic loops.
7. Security: `eval/exec`, `pickle` on untrusted data, `yaml.load`, `subprocess(shell=True)`, path traversal.
8. Tests: missing cases, tests that cannot fail.

## Expected output
Tool output summary, findings as `severity — file:line — issue — fix`, score /10, top-3 fixes.

## Validation checklist
- [ ] Tool commands actually run; output included
- [ ] Each finding has a location and a fix
- [ ] Security items checked explicitly
- [ ] No style nitpicks presented as bugs

## Known limitations
- Static review misses concurrency and environment-dependent bugs.
- Without usage context, some "issues" may be intentional.

## Example
**Input:** audit `projects/ai_agent/tools.py`.
**Output (excerpt):** ✓ no `eval` — arithmetic uses an AST whitelist with exponent cap; ✓ note names validated by regex (blocks `../`); minor — `Tool.run` catches a fixed exception list, so an unexpected `TypeError` propagates (intended: surfaces bugs). Score 8.5/10.
