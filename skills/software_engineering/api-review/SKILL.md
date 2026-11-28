---
name: api-review
description: Review an HTTP API (FastAPI or similar) for contract design, validation, error handling, security, performance and tests. Use when building, reviewing or testing an API endpoint or service.
---

# API review

## Purpose
APIs that are predictable for clients and safe to expose.

## When to activate
New/changed endpoints, "review my FastAPI app", before exposing a service.

## Required inputs
- API code, intended clients, auth requirements, expected load.

## Procedure
1. Contract: resource naming, methods, status codes, request/response models (Pydantic), versioning.
2. Validation: length/range limits on every field, reject unknown fields where appropriate.
3. Errors: consistent error shape, 4xx for client errors, no stack traces leaked.
4. Security: authentication/authorisation (none is acceptable only on localhost), CORS policy, rate limiting, no secrets in responses or logs, injection risks.
5. Performance: heavy objects loaded once (startup/cache), timeouts on downstream calls, pagination.
6. Observability: request logging, latency metrics, health endpoint.
7. Tests: `fastapi.testclient.TestClient` for success, validation (422), not found, edge inputs.

## Expected output
Endpoint table (method | path | request | response | codes), findings by severity, missing tests.

## Validation checklist
- [ ] Every endpoint has request/response models
- [ ] 422 path tested
- [ ] Auth decision explicit
- [ ] Health endpoint present

## Known limitations
- Load behaviour needs a load test, not review.
- Security review of auth flows may need a specialist.

## Example
**Input:** `projects/rag_application/api.py`.
**Output (excerpt):** `/health` GET ✓, `/ask` POST with `question` 1–1000 chars ✓ (422 tested), `/sources` GET ✓. HIGH if exposed beyond localhost: no authentication or rate limit — add API key dependency + limiter before deployment.
