---
name: agent-workflow-design
description: Design bounded AI agent workflows — task decomposition, tool selection, permissions by risk, human approval, execution limits, logging and evaluation. Use when building or reviewing an AI agent, tool-using LLM app, or multi-agent workflow.
---

# Agent workflow design

## Purpose
Design agents that are useful and controllable: they can act, but only within explicit limits.

## When to activate
"Build an agent that…", "let the model use tools", "automate this workflow with AI", reviewing an agent's safety.

## Required inputs
- Task types, available systems/APIs, which actions are reversible, who approves risky actions.

## Procedure
1. List tasks and decompose into steps; decide planner type (rules, LLM, hybrid).
2. Define tools with schemas (Pydantic), one responsibility each. No generic shell/HTTP/file tools.
3. Classify each tool: LOW (read-only), MEDIUM (reversible writes in a sandbox), HIGH (destructive/external) → human approval.
4. Set limits: max steps, time budget, token/cost budget, retries.
5. Validate inputs before execution and outputs after (result checks).
6. Log a trace (plan, each step, decision, result) for audit.
7. Report completed / failed / denied / unplanned work honestly.
8. Evaluate: scripted tasks incl. adversarial ones (injection asking to delete), limit tests, approval tests.
Reference implementation: `projects/ai_agent/` and `tests/agent/test_agent.py`.

## Expected output
Tool table (name | schema | risk | approval), limits, architecture, trace format, evaluation cases.

## Validation checklist
- [ ] No unrestricted tools
- [ ] HIGH risk requires approval; default is deny
- [ ] Limits enforced and tested
- [ ] Prompt-injection case tested (instructions inside data are not executed)

## Known limitations
- LLM planners can produce plausible but wrong plans; validation catches format, not intent.
- Approval fatigue: too many prompts → users click yes; keep HIGH rare.

## Example
**Input:** "explain data leakage prevention then inspect data/samples/synthetic_customers.csv"
**Output (real run):** plan = [search_docs (LOW), inspect_dataset (LOW)] → both completed; "delete note x" → denied (HIGH, no approval); 5× calculator with max_steps=3 → stopped after 3.
