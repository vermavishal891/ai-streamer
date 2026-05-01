# AI Streamer

AI Streamer is a modular, Docker-first scaffold for an autonomous AI Twitch streamer. It discovers browser games, locks one comedic personality per stream day, generates Twitch-safe dark humor, controls OBS through WebSocket, exposes a Next.js dashboard and overlay, and stores strategy-memory learning data.

## What Is Implemented

- FastAPI control plane with session, config, game, personality, safety, voice, stats, chat command, commentary, and OBS endpoints.
- Daily Personality Mode with five fixed profiles and no personality switching during active sessions.
- Dark Humor Safety Filter for speech/chat candidates.
- Game discovery plus admission gate that blocks login, payment, download, adult, casino, and configured blocked domains.
- Twitch command router for `!game`, `!personality`, `!next`, `!stats`, and `!chaos`.
- Strategy-memory learning note generator.
- Safety-filtered voice system with mock fallback and an ElevenLabs adapter that writes generated audio files when `VOICE_NETWORK_ENABLED=true`.
- SQLAlchemy models for games, sessions, performance logs, personality states, chat logs, strategies, speech logs, and safety events.
- Celery worker/beat setup with Redis.
- Next.js admin dashboard and transparent OBS overlay.
- Recent safe chat highlights on the stream overlay and generated OBS stream frame.
- Docker Compose topology for backend, worker, beat, frontend, PostgreSQL, Redis, browser runner, OBS, and browser-runner noVNC.
- Browser-runner stream-frame generation for OBS images, avoiding the Docker OBS browser-source plugin dependency.

## Local Setup

1. Copy `.env.example` to `.env` and fill Twitch, OBS, AI, and TTS secrets.
2. Run `docker compose up --build`.
3. Open the dashboard at `http://localhost:3000`.
4. Click **OBS Apply** in the dashboard. This creates an OBS scene that reads `/stream/frame.png`, the shared gameplay frame produced by `browser-runner`.
5. If `TWITCH_STREAM_KEY` is set, **Go Live** asks OBS to start Twitch streaming.
6. Start a session from the dashboard or with:

```bash
curl -X POST http://localhost:8000/api/sessions/start
```

The dashboard includes a live browser-runner view at `http://localhost:6081`.
The overlay page speaks new commentary with browser speech synthesis; keep the
overlay open or add it to OBS to hear the mock voice path.

## API Surface

- `POST /api/sessions/start`, `POST /api/sessions/stop`, `GET /api/sessions/current`
- `GET /api/config`, `PUT /api/config`
- `GET /api/system/readiness`
- `POST /api/games/discover`, `POST /api/games/next`, `GET /api/games/current`
- `GET /api/personalities/current`, `PUT /api/personalities/override`
- `POST /api/safety/validate`
- `POST /api/commentary/react`
- `POST /api/voice/speak`
- `POST /api/gameplay/observe`
- `POST /api/learning/strategy-note`
- `POST /api/chat/command`
- `GET /api/chat/actions`, `POST /api/chat/actions/next`
- `GET /api/twitch/oauth-url`
- `GET /api/twitch/oauth/callback`
- `POST /api/twitch/token/refresh`
- `POST /api/twitch/eventsub/chat-subscription`
- `POST /api/twitch/eventsub/message`
- `POST /api/obs/bootstrap-plan`
- `POST /api/obs/bootstrap`
- `POST /api/obs/start-stream`, `POST /api/obs/stop-stream`
- `GET /api/audit/snapshot`
- `GET /metrics`
- `GET /api/stats`, `GET /api/obs/status`
- `WS /ws/overlay`, `WS /ws/events`

## Configuration

Default config lives at `config/default.yaml`. Secrets belong in `.env`, never YAML.
If the dashboard is served from a different origin, set `CORS_ALLOWED_ORIGINS`
to a comma-separated list of allowed browser origins.
Twitch chat replies are parsed by default, but live sending is disabled unless
`TWITCH_CHAT_SEND_ENABLED=true` is set.

Important fields:
- `total_stream_time`
- `number_of_games`
- `time_per_game`
- `allowed_websites`
- `blocked_websites`
- `game_categories`
- `personality_mode`
- `daily_personality_schedule`
- `voice_provider`
- `twitch_channel`
- `obs_scene`
- `humor_level`
- `safety_mode`
- `timezone`

## Safety Rules

The safety layer blocks:
- Hate, slurs, or protected-class targeting
- Sexual or explicit content
- Real-world tragedy references
- Self-harm encouragement or references
- Doxxing/private information
- Graphic or threatening violence

Allowed humor is self-deprecating, absurd, game-related, sarcastic, and fictional.

## Testing

Backend tests:

```bash
python -m pytest backend/tests -q
```

Frontend utility tests:

```bash
npm.cmd --prefix frontend test
```

Docker smoke test:

```bash
docker compose up --build
docker compose ps
```

Live smoke test after the stack is running:

```powershell
.\scripts\smoke_test.cmd
```

## MVP vs Production

MVP includes the full modular service shape, daily personality locking, safe dark humor, overlay/dashboard, mocked provider fallbacks, Twitch/OBS adapter surfaces, and game discovery/admission logic.

Production hardening should add real EventSub subscription lifecycle management, OBS scene bootstrapping, robust browser-game control policies, cloud vision/LLM failover, Prometheus/Grafana, replay traces, provider cost controls, and a larger safety evaluation corpus.
