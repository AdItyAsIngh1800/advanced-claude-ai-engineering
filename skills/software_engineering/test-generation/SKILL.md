---
name: test-generation
description: Generate meaningful pytest tests — behaviour, edge cases, error paths, regression and ML-specific checks — and verify they can fail. Use when asked to write tests, raise coverage, or after implementing a feature without tests.
---

# Test generation

## Purpose
Tests that catch real bugs, not tests that only execute code.

## When to activate
"Write tests for…", new feature without tests, bug fix (add regression test first). Run by `qa-testing-engineer`.

## Required inputs
- Code under test, its intended behaviour, known bugs/edge cases.

## Procedure
1. List behaviours (given/when/then) from docstrings and usage, not from the implementation.
2. Cover: happy path, boundaries, invalid input, error paths, idempotence/determinism.
3. ML specifics: shapes, value ranges, seed reproducibility, beats baseline, leakage (fitted stats == train stats).
4. LLM/RAG specifics: must-abstain inputs, citation validity, injection text in documents.
5. Use fixtures and `tmp_path`; no network, no real secrets; mark slow/integration tests.
6. **Mutation check**: break the code deliberately (flip an operator) and confirm at least one test fails; revert.
7. Run `pytest -q` and report the real output.

## Expected output
New test files, behaviour list mapped to tests, pytest output, the mutation check result.

## Validation checklist
- [ ] Each test asserts behaviour, not implementation details
- [ ] At least one edge case and one error path per function
- [ ] Mutation check performed
- [ ] Suite passes and runs quickly

## Known limitations
- Coverage % is not quality; high coverage can still miss logic errors.
- Tests encode the author's understanding; wrong specs give wrong tests.

## Example
**Input:** hook `post_edit_quality.py`.
**Output (in repo):** `test_post_edit_runs_related_tests` creates `calc.py` with `return a - b` and a test expecting 4 → hook must exit 2 with "pytest failed" (the bug is the mutation; the test fails without the hook's check).
