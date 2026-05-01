# Agents

Runtime agent code lives in `backend/app/agents` for now. This top-level folder marks the subsystem boundary for future split services.

Owned responsibilities:
- Browser game discovery
- Game admission and safety checks
- Gameplay control loops
- Celery task entrypoints
