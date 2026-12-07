# M2 — AI / Agents Module Documentation

AI decision-support layer for RescueFlow AI / Praesto AI. It turns a raw citizen
emergency message into structured, validated information, applies deterministic safety
and priority rules, and recommends resources and volunteers for **human** approval.

> The AI only *recommends*. M1 owns all database writes, authorization and approvals.
> The module never dispatches help, never diagnoses, and never fabricates facts.

---

## Architecture

```
Citizen message
      │
      ▼
Understanding Agent  (deterministic extraction + optional Groq enrichment)
      │
      ▼
Safety Rules Engine  (deterministic, reviewed; cannot be overridden by the LLM)
      │
      ▼
Priority Agent       (deterministic P1–P4 / Unknown, explainable)
      │
      ▼
Handoff Agent        (factual summary; no new facts)
```

Resource and Volunteer agents run in the **assignment** workflow, where M1 supplies
read-only inventory and volunteer snapshots.

### Design principle: deterministic-first, Groq-enhanced
- A pure-Python deterministic pipeline always runs, so the backend and tests work
  **offline** with no Groq key, and results are reproducible.
- When `GROQ_API_KEY` is set, Groq enriches only fields the deterministic pass left
  empty. Deterministic **safety rules can never be downgraded by the LLM.**
- On any Groq failure the code falls back to the deterministic result — it never
  substitutes fabricated emergency data.

---

## File map (all under `backend/app/`)

| Path | Purpose |
|---|---|
| `schemas/ai_schemas.py` | M2-owned Pydantic contracts between agents |
| `services/groq_service.py` | Reusable Groq client (lazy import, retries, JSON validation) |
| `prompts/understanding_prompt.py`, `prompts/handoff_prompt.py` | Role-specific prompts |
| `rules/safety_rules.py` | Reviewed safety indicators → flags + guidance |
| `rules/priority_rules.py` | Deterministic P1–P4 / Unknown logic |
| `agents/emergency_agent.py` | Understanding Agent |
| `agents/priority_agent.py` | Priority Agent |
| `agents/resource_agent.py` | Resource Agent (inventory comparison) |
| `agents/volunteer_agent.py` | Volunteer Agent (skill/availability matching) |
| `agents/handoff_agent.py` | Handoff Agent (factual summary) |
| `workflows/pipeline.py` | Core functions — single source of truth |
| `workflows/graph.py` | LangGraph orchestration (conditional routing) |
| `workflows/emergency_workflow.py` | `invoke_emergency_workflow()` (graph → pipeline fallback) |
| `workflows/assignment_workflow.py` | `invoke_assignment_workflow()` |
| `services/ai.py` | **M1's integration seam**, now wired to the above |

---

## Integration seam (owned by M1, implemented by M2)

`app/services/ai.py` exposes two functions the FastAPI endpoints call:

- `run_emergency_workflow(message, context) -> dict` → matches `AnalyzeResponse`
  (`category, priority, facts, risk_indicators, missing_information, immediate_action_required`).
- `suggest_assignments(case, available_resources, available_volunteers) -> dict`
  → `{case_id, suggestions:[{resource_id, volunteer_id, quantity, reason}]}`.

Both raise `AIWorkflowError` on real failure so the API returns a controlled 502
instead of fabricating data.

---

## Configuration (`backend/.env`)

| Variable | Required | Notes |
|---|---|---|
| `GROQ_API_KEY` | optional | Blank → deterministic offline mode. Free key: console.groq.com |
| `GROQ_MODEL` | optional | A currently supported Groq model (default `llama-3.3-70b-versatile`) |
| `BACKEND_URL` | optional | Base URL for any helper that calls M1 APIs |

Install deps:
```
pip install -r requirements.txt    # includes groq, langgraph, langchain-core
```

---

## Running

```
cd backend
uvicorn app.main:app --reload
# POST /api/emergency/analyze  {"message": "..."}
```

Tests:
```
cd backend
pytest -q
```

M2 test files: `test_emergency_agent.py`, `test_priority_agent.py`,
`test_resource_agent.py`, `test_volunteer_agent.py`, `test_handoff_agent.py`,
`test_workflow.py`. M1's existing tests continue to pass unchanged.

---

## Safety & limitations

- The guidance strings in `rules/safety_rules.py` are **engineering placeholders**
  pending review by qualified reviewers; they are not a validated medical protocol.
- Priority output is decision-support, not a clinical triage classification.
- Unknown information stays unknown. Inventory/volunteer availability is only ever
  reported from real backend snapshots, never invented.
- Secrets stay in `.env` (never committed); logs avoid sensitive personal data.
