# AI Streamer Checkpoint

Last updated: 2026-05-01

## Current State

- Game visibility works through the browser-runner noVNC view at `http://localhost:6081/vnc.html?autoconnect=1&resize=scale`.
- Admin dashboard runs at `http://localhost:3000`.
- Backend API runs at `http://localhost:8000`.
- OBS noVNC runs at `http://localhost:6080/vnc.html?autoconnect=1&resize=scale`.
- OBS WebSocket is expected at `ws://obs:4455`.

## Implemented

- Modular FastAPI backend, Celery worker/beat, Redis, PostgreSQL, Next.js dashboard/overlay, browser-runner, and containerized OBS.
- Five fixed streamer personalities with Daily Personality Mode session lock.
- Safe dark-humor filter before voice/chat output.
- Twitch command handling for `!game`, `!personality`, `!next`, `!stats`, and `!chaos`.
- Chat influence queue for controlled `!next` and `!chaos` actions consumed by browser-runner.
- Twitch OAuth URL, callback token exchange, token refresh, EventSub payload parsing, and safe chat-send gate.
- Game discovery/admission gate with blocked terms, blocked domains, and optional allowed-domain list.
- Playwright browser-runner that plays current browser games and generates periodic commentary.
- Shared `/stream/frame.png` OBS frame pipeline using OBS `image_source`.
- Recent safe chat highlights show on the web overlay and generated OBS stream frame.
- Timed game switching and total stream auto-stop.
- Learned controls can influence future gameplay action planning.
- Dashboard config editor, session controls, OBS apply, and OBS start/stop buttons.
- SQL persistence for sessions, games, performance, chat, strategies, speech, and safety audit events.
- Runtime readiness endpoint and dashboard status card for missing required environment keys.
- Prometheus-style `/metrics` endpoint from repository audit counters.
- ElevenLabs adapter writes generated audio files when `VOICE_NETWORK_ENABLED=true`; mock fallback remains default.

## Recent Verified Commands

- `C:\Python313\python.exe scripts\run_backend_tests.py`
- `node frontend\tests\overlay.test.mjs`
- `npm.cmd --prefix frontend run build`
- `C:\Python313\python.exe -m py_compile browser-runner\runner.py`
- `docker compose build backend`
- `docker run --rm ai-streamer-backend pytest /app/tests -q`

## Resume Notes

- Do not print `.env` secrets.
- If Docker rebuild/restart is needed, prefer:

```powershell
docker compose up -d --build --remove-orphans
```

- If browser-runner or OBS image rebuilds fail from sandbox access, ask for elevated Docker approval or have the user run the command.
- Next good work items: production readiness checks, safer autonomous chat action handling, stronger gameplay control memory, EventSub runner lifecycle, and observability/logging.
