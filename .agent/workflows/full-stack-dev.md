---
description: common full stack development and verification workflow
---

# Full-Stack Development Workflow

This workflow summarizes the steps to add or modify features across the entire desk.

## 1. Backend: Node/Agent Logic
1. Update `app/graph/state.py` if adding new data fields.
2. Implement agent logic in `app/agents/`.
3. Create/Modify nodes in `app/graph/nodes.py`.
4. Link nodes in `app/graph/workflow.py`.

## 2. Backend: API Exposed
1. Update schemas in `app/schemas/requests.py` for response consistency.
2. Update `app/api/routes.py` to serialize and return the new state.

## 3. Frontend: Logic & Service
1. Update `frontend/src/lib/api.ts` with new fetch functions if needed.
2. Update `frontend/src/components/Dashboard.tsx` to handle new states or agent statuses.

## 4. Verification
// turbo
1. Restart backend: `uvicorn app.main:app --reload`
// turbo
2. Verify API health: `curl http://localhost:8000/health`
3. Run analysis via UI and check the "Protocol Audit Trail" for logs.
