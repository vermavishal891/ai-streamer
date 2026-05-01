from __future__ import annotations

import os
import secrets
from datetime import date
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from app.agents.discovery import GameAdmissionGate, GameDiscoveryAgent
from app.agents.player import GamePlayerAgent
from app.brain.streamer import StreamerBrain
from app.database import create_tables_with_retry
from app.learning.engine import LearningEngine
from app.monitoring.metrics import snapshot_to_prometheus
from app.monitoring.readiness import build_readiness_snapshot
from app.obs.controller import ObsController
from app.personality.engine import PersonalityEngine
from app.safety.dark_humor import DarkHumorSafetyFilter
from app.schemas import GameplayObservation, PerformanceLog
from app.state import state
from app.twitch.auth import TWITCH_TOKEN_URL, TwitchOAuthConfig
from app.twitch.commands import TwitchCommandRouter
from app.twitch.eventsub import EventSubMessageParser, build_chat_message_subscription_payload
from app.twitch.service import TwitchService
from app.voice.session import SessionSpeechService

app = FastAPI(title="AI Streamer", version="0.1.0")
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
command_router = TwitchCommandRouter()
safety_filter = DarkHumorSafetyFilter()
eventsub_parser = EventSubMessageParser()
player_agent = GamePlayerAgent()
learning_engine = LearningEngine()


@app.on_event("startup")
async def startup() -> None:
    create_tables_with_retry()


def record_best_effort(operation) -> None:
    try:
        operation()
    except Exception as exc:
        print(f"repository write skipped: {exc}")


class BestEffortSpeechAudit:
    def record_safety_event(self, session_id, source, input_text, decision) -> None:
        record_best_effort(
            lambda: state.repository.record_safety_event(
                session_id=session_id,
                source=source,
                input_text=input_text,
                decision=decision,
            )
        )

    def record_speech(self, session_id, personality, text, provider) -> None:
        record_best_effort(
            lambda: state.repository.record_speech(
                session_id=session_id,
                personality=personality,
                text=text,
                provider=provider,
            )
        )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/system/readiness")
async def system_readiness() -> dict[str, object]:
    return build_readiness_snapshot(os.environ)


@app.get("/api/config")
async def get_config() -> dict[str, Any]:
    return state.config_manager.config.to_dict()


@app.put("/api/config")
async def update_config(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        return state.update_config(payload).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/sessions/start")
async def start_session(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = payload or {}
    start_date = date.fromisoformat(payload["date"]) if "date" in payload else None
    try:
        session = state.orchestrator.start(today=start_date)
        record_best_effort(lambda: state.repository.record_session_start(session))
        return session.to_overlay_payload()
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/sessions/stop")
async def stop_session() -> dict[str, Any]:
    try:
        session = state.orchestrator.stop()
        record_best_effort(lambda: state.repository.record_session_stop(session))
        return session.to_overlay_payload()
    except RuntimeError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/sessions/current")
async def current_session() -> dict[str, Any]:
    try:
        return state.orchestrator.current().to_overlay_payload()
    except RuntimeError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/games/discover")
async def discover_games(payload: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    payload = payload or {}
    config = state.config_manager.config
    gate = GameAdmissionGate(
        blocked_websites=config.blocked_websites,
        allowed_websites=config.allowed_websites,
    )
    agent = GameDiscoveryAgent(gate=gate, seed_urls=payload.get("seed_urls"))
    games = agent.discover(
        categories=payload.get("categories", config.game_categories),
        limit=int(payload.get("limit", config.number_of_games)),
    )
    return [game.to_dict() for game in games]


@app.post("/api/games/next")
async def next_game() -> dict[str, Any]:
    try:
        return state.orchestrator.next_game().to_overlay_payload()
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/games/current")
async def current_game() -> dict[str, Any]:
    session = state.orchestrator.current()
    if session.status.value != "running":
        raise HTTPException(status_code=409, detail="stream session is not running")
    return session.current_game.to_dict()


@app.get("/api/personalities/current")
async def current_personality() -> dict[str, Any]:
    return state.orchestrator.current().locked_personality.to_dict()


@app.put("/api/personalities/override")
async def override_personality(payload: dict[str, str]) -> dict[str, str]:
    try:
        state.orchestrator.override_personality(payload["personality"])
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    PersonalityEngine().get(payload["personality"])
    return {"status": "ok"}


@app.post("/api/safety/validate")
async def validate_safety(payload: dict[str, str]) -> dict[str, Any]:
    text = payload.get("text", "")
    decision = safety_filter.validate(text)
    session_id = None
    try:
        session_id = state.orchestrator.current().session_id
    except RuntimeError:
        pass
    record_best_effort(
        lambda: state.repository.record_safety_event(
            session_id=session_id,
            source=payload.get("source", "api"),
            input_text=text,
            decision=decision,
        )
    )
    return decision.to_dict()


@app.get("/api/stats")
async def stats() -> dict[str, int]:
    try:
        session = state.orchestrator.current()
        return {
            "games_played": session.games_played,
            "deaths": session.deaths,
            "best_score": session.best_score,
        }
    except RuntimeError:
        return {"games_played": 0, "deaths": 0, "best_score": 0}


@app.post("/api/chat/command")
async def chat_command(payload: dict[str, str]) -> dict[str, Any]:
    session = None
    try:
        session = state.orchestrator.current()
        current = {
            "game_title": session.current_game.title,
            "personality_name": session.locked_personality.name,
            "stats": {
                "games_played": session.games_played,
                "deaths": session.deaths,
                "best_score": session.best_score,
            },
        }
    except RuntimeError:
        current = {"game_title": "offline", "personality_name": "offline", "stats": {}}
    result = command_router.handle(
        payload.get("message", ""), payload.get("user_login", "viewer"), current
    )
    safe = safety_filter.validate(result.message)
    if session and safe.approved and payload.get("message", "").strip():
        session.chat_highlights.append(
            f"{payload.get('user_login', 'viewer')}: {payload.get('message', '').strip()[:80]}"
        )
        session.chat_highlights = session.chat_highlights[-3:]
    queued_action = None
    if result.accepted and result.action:
        queued_action = state.chat_influence.enqueue(
            action=result.action,
            user_login=payload.get("user_login", "viewer"),
        )
    record_best_effort(
        lambda: state.repository.record_chat(
            session_id=state.orchestrator.current().session_id,
            user_login=payload.get("user_login", "viewer"),
            message=payload.get("message", ""),
            command=payload.get("message", "").split(" ", 1)[0],
            moderation_status="approved" if safe.approved else "blocked",
            bot_reply=safe.text,
        )
    )
    return {
        "accepted": result.accepted,
        "message": safe.text,
        "action": result.action,
        "queued_action": queued_action,
    }


@app.get("/api/chat/actions")
async def chat_actions_snapshot() -> dict[str, int]:
    return state.chat_influence.snapshot()


@app.post("/api/chat/actions/next")
async def next_chat_action() -> dict[str, object]:
    return state.chat_influence.pop_next()


@app.get("/api/audit/snapshot")
async def audit_snapshot() -> dict[str, int]:
    return state.repository.snapshot()


@app.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics() -> str:
    return snapshot_to_prometheus(state.repository.snapshot())


@app.get("/api/twitch/oauth-url")
async def twitch_oauth_url(
    redirect_uri: str | None = None,
    state_value: str | None = None,
) -> dict[str, str]:
    client_id = os.getenv("TWITCH_CLIENT_ID", "")
    if not client_id:
        raise HTTPException(status_code=409, detail="TWITCH_CLIENT_ID is not configured")
    redirect_uri = redirect_uri or os.getenv(
        "TWITCH_REDIRECT_URI",
        "http://localhost:8000/api/twitch/oauth/callback",
    )
    oauth_state = state_value or secrets.token_urlsafe(24)
    url = TwitchOAuthConfig(client_id=client_id, redirect_uri=redirect_uri).authorization_url(
        state=oauth_state
    )
    return {"url": url, "state": oauth_state}


@app.get("/api/twitch/oauth/callback")
async def twitch_oauth_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    if error:
        raise HTTPException(status_code=400, detail=error)
    if not code:
        raise HTTPException(status_code=422, detail="code is required")
    client_id = os.getenv("TWITCH_CLIENT_ID", "")
    client_secret = os.getenv("TWITCH_CLIENT_SECRET", "")
    redirect_uri = os.getenv(
        "TWITCH_REDIRECT_URI",
        "http://localhost:8000/api/twitch/oauth/callback",
    )
    if not client_id or not client_secret:
        raise HTTPException(
            status_code=409,
            detail="TWITCH_CLIENT_ID and TWITCH_CLIENT_SECRET are required",
        )
    import httpx

    config = TwitchOAuthConfig(client_id=client_id, redirect_uri=redirect_uri)
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(
            TWITCH_TOKEN_URL,
            data=config.token_exchange_payload(code=code, client_secret=client_secret),
        )
        response.raise_for_status()
        token_payload = response.json()
    return {"state": state, **token_payload}


@app.post("/api/twitch/token/refresh")
async def twitch_refresh_token(payload: dict[str, str] | None = None) -> dict[str, Any]:
    payload = payload or {}
    client_id = os.getenv("TWITCH_CLIENT_ID", "")
    client_secret = os.getenv("TWITCH_CLIENT_SECRET", "")
    refresh_token = payload.get("refresh_token") or os.getenv("TWITCH_REFRESH_TOKEN", "")
    redirect_uri = os.getenv(
        "TWITCH_REDIRECT_URI",
        "http://localhost:8000/api/twitch/oauth/callback",
    )
    if not all([client_id, client_secret, refresh_token]):
        raise HTTPException(
            status_code=409,
            detail="TWITCH_CLIENT_ID, TWITCH_CLIENT_SECRET, and TWITCH_REFRESH_TOKEN are required",
        )
    import httpx

    config = TwitchOAuthConfig(client_id=client_id, redirect_uri=redirect_uri)
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(
            TWITCH_TOKEN_URL,
            data=config.refresh_payload(
                refresh_token=refresh_token,
                client_secret=client_secret,
            ),
        )
        response.raise_for_status()
        return response.json()


@app.post("/api/twitch/eventsub/chat-subscription")
async def twitch_chat_subscription(payload: dict[str, Any]) -> dict[str, Any]:
    session_id = payload.get("session_id", "")
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required")
    dry_run = payload.get("dry_run", True) is not False
    service = TwitchService()
    if dry_run:
        return {
            "created": False,
            "reason": "dry_run",
            "payload": build_chat_message_subscription_payload(
                session_id=session_id,
                broadcaster_user_id=service.broadcaster_id,
                bot_user_id=service.bot_user_id,
            ),
        }
    return await service.create_chat_message_subscription(session_id)


@app.post("/api/twitch/eventsub/message")
async def twitch_eventsub_message(payload: dict[str, Any]) -> dict[str, Any]:
    chat_message = eventsub_parser.parse(payload)
    if chat_message is None:
        return {"accepted": False, "reason": "ignored_or_duplicate"}
    command_result = await chat_command(
        {"message": chat_message.text, "user_login": chat_message.user_login}
    )
    twitch_delivery = {"is_sent": False, "drop_reason": {"code": "command_not_accepted"}}
    if command_result.get("accepted"):
        twitch_delivery = await TwitchService().maybe_send_chat_message(
            command_result["message"],
            reply_to=chat_message.message_id,
        )
    return {
        "accepted": True,
        "message_id": chat_message.message_id,
        "user_login": chat_message.user_login,
        "command": command_result,
        "twitch_delivery": twitch_delivery,
    }


@app.post("/api/commentary/react")
async def react(payload: dict[str, Any]) -> dict[str, Any]:
    session = state.orchestrator.current()
    observation = GameplayObservation(
        screenshot_ref=payload.get("screenshot_ref", ""),
        ocr_text=payload.get("ocr_text", ""),
        detected_ui=payload.get("detected_ui", []),
        score=int(payload.get("score", 0)),
        deaths=int(payload.get("deaths", 0)),
        progress=float(payload.get("progress", 0)),
    )
    decision = StreamerBrain().react(
        observation,
        session.locked_personality,
        state.config_manager.config.humor_level,
    )
    session.recent_commentary = decision.text
    return decision.to_dict()


@app.post("/api/voice/speak")
async def voice_speak(payload: dict[str, Any]) -> dict[str, Any]:
    text = payload.get("text", "")
    if not text.strip():
        raise HTTPException(status_code=422, detail="text is required")
    try:
        session = state.orchestrator.current()
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail="no active stream session") from exc
    service = SessionSpeechService(
        repository=BestEffortSpeechAudit(),
        safety_filter=safety_filter,
    )
    result = await service.speak(
        session=session,
        text=text,
        provider_name=state.config_manager.config.voice_provider,
    )
    return result.to_dict()


@app.post("/api/gameplay/observe")
async def gameplay_observe(payload: dict[str, Any]) -> dict[str, Any]:
    session = state.orchestrator.current()
    observation = GameplayObservation(
        screenshot_ref=payload.get("screenshot_ref", ""),
        ocr_text=payload.get("ocr_text", ""),
        detected_ui=payload.get("detected_ui", []),
        score=int(payload.get("score", 0)),
        deaths=int(payload.get("deaths", 0)),
        progress=float(payload.get("progress", 0)),
    )
    action = player_agent.plan_action(
        observation,
        learned_controls=session.current_game.learned_controls,
    )
    session.deaths += max(0, observation.deaths)
    session.best_score = max(session.best_score, observation.score)
    record_best_effort(
        lambda: state.repository.record_performance(
            session_id=session.session_id,
            game_url=session.current_game.url,
            performance=PerformanceLog(
                score=observation.score,
                deaths=observation.deaths,
                progress=observation.progress,
                actions=int(payload.get("actions", 1)),
                duration=int(payload.get("duration", 1)),
            ),
        )
    )
    return {
        "action": {
            "action_type": action.action_type,
            "target": action.target,
            "confidence": action.confidence,
            "reason": action.reason,
            "cooldown": action.cooldown,
        },
        "stats": {
            "deaths": session.deaths,
            "best_score": session.best_score,
            "games_played": session.games_played,
        },
    }


@app.post("/api/learning/strategy-note")
async def strategy_note(payload: dict[str, Any]) -> dict[str, Any]:
    session = state.orchestrator.current()
    logs = [
        PerformanceLog(
            score=int(item.get("score", 0)),
            deaths=int(item.get("deaths", 0)),
            progress=float(item.get("progress", 0)),
            actions=int(item.get("actions", 0)),
            duration=int(item.get("duration", 0)),
        )
        for item in payload.get("logs", [])
    ]
    note = learning_engine.generate_strategy_note(
        game_id=payload.get("game_id", session.current_game.url),
        controls=payload.get("controls", session.current_game.learned_controls),
        logs=logs,
    )
    session.current_game.learned_controls.update(payload.get("controls", {}))
    record_best_effort(
        lambda: state.repository.record_strategy(game_url=session.current_game.url, note=note)
    )
    return note.to_dict()


@app.get("/api/obs/status")
async def obs_status() -> dict[str, Any]:
    status = await ObsController(scene_name=state.config_manager.config.obs_scene).status()
    return {"connected": status.connected, "streaming": status.streaming, "scene": status.scene}


@app.post("/api/obs/bootstrap-plan")
async def obs_bootstrap_plan(payload: dict[str, str] | None = None) -> dict[str, Any]:
    payload = payload or {}
    controller = ObsController(scene_name=state.config_manager.config.obs_scene)
    overlay_url = payload.get("overlay_url", "http://frontend:3000/overlay")
    game_url = payload.get("game_url", controller.default_game_view_url())
    frame_path = payload.get("frame_path", controller.default_stream_frame_path())
    return {"requests": controller.scene_bootstrap_requests(overlay_url, game_url, frame_path)}


@app.post("/api/obs/bootstrap")
async def obs_bootstrap(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = payload or {}
    controller = ObsController(scene_name=state.config_manager.config.obs_scene)
    overlay_url = payload.get("overlay_url", "http://frontend:3000/overlay")
    game_url = payload.get("game_url", controller.default_game_view_url())
    frame_path = payload.get("frame_path", controller.default_stream_frame_path())
    requests = controller.scene_bootstrap_requests(overlay_url, game_url, frame_path)
    dry_run = payload.get("dry_run", True) is not False
    return await controller.execute_requests(requests, dry_run=dry_run)


@app.post("/api/obs/start-stream")
async def obs_start_stream(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = payload or {}
    controller = ObsController(scene_name=state.config_manager.config.obs_scene)
    dry_run = payload.get("dry_run", True) is not False
    return await controller.execute_requests(
        controller.stream_control_requests("start"),
        dry_run=dry_run,
    )


@app.post("/api/obs/stop-stream")
async def obs_stop_stream(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = payload or {}
    controller = ObsController(scene_name=state.config_manager.config.obs_scene)
    dry_run = payload.get("dry_run", True) is not False
    return await controller.execute_requests(
        controller.stream_control_requests("stop"),
        dry_run=dry_run,
    )


@app.websocket("/ws/overlay")
async def overlay_socket(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            await websocket.receive_text()
            try:
                await websocket.send_json(state.orchestrator.current().to_overlay_payload())
            except RuntimeError:
                await websocket.send_json({"status": "idle"})
    except WebSocketDisconnect:
        return


@app.websocket("/ws/events")
async def events_socket(websocket: WebSocket) -> None:
    await websocket.accept()
    await websocket.send_json({"type": "connected"})
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        return
