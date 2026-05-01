from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from io import BytesIO
import os
from pathlib import Path
import time
from typing import Any

import httpx
from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright


BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")
COMMENTARY_INTERVAL_SECONDS = float(os.getenv("COMMENTARY_INTERVAL_SECONDS", "12"))
STREAM_FRAME_PATH = Path(os.getenv("STREAM_FRAME_PATH", "/stream/frame.png"))
FRAME_WIDTH = int(os.getenv("STREAM_FRAME_WIDTH", "1280"))
FRAME_HEIGHT = int(os.getenv("STREAM_FRAME_HEIGHT", "720"))


def _font(size: int) -> ImageFont.ImageFont:
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if Path(font_path).exists():
        return ImageFont.truetype(font_path, size=size)
    return ImageFont.load_default()


TITLE_FONT = _font(26)
BODY_FONT = _font(18)
SMALL_FONT = _font(15)


def _text(value: Any, fallback: str = "") -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    return text or fallback


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _fit_frame(image: Image.Image) -> Image.Image:
    source = image.convert("RGB")
    scale = min(FRAME_WIDTH / source.width, FRAME_HEIGHT / source.height)
    next_size = (max(1, int(source.width * scale)), max(1, int(source.height * scale)))
    resized = source.resize(next_size)
    canvas = Image.new("RGB", (FRAME_WIDTH, FRAME_HEIGHT), (8, 10, 14))
    canvas.paste(resized, ((FRAME_WIDTH - next_size[0]) // 2, (FRAME_HEIGHT - next_size[1]) // 2))
    return canvas


def _atomic_save(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f"{path.stem}.tmp{path.suffix}")
    image.save(temporary_path, format="PNG")
    os.replace(temporary_path, path)


def _draw_badge(draw: ImageDraw.ImageDraw, xy: tuple[int, int], label: str, value: str) -> None:
    x, y = xy
    draw.text((x, y), label.upper(), fill=(172, 183, 196, 255), font=SMALL_FONT)
    draw.text((x, y + 20), value[:52], fill=(255, 255, 255, 255), font=BODY_FONT)


def _session_timer(session: dict[str, Any]) -> str:
    started_at = session.get("started_at")
    if not started_at:
        return "00:00:00"
    try:
        parsed = datetime.fromisoformat(str(started_at))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        elapsed = max(0, int((datetime.now(timezone.utc) - parsed).total_seconds()))
    except ValueError:
        elapsed = 0
    hours = elapsed // 3600
    minutes = (elapsed % 3600) // 60
    seconds = elapsed % 60
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def _draw_overlay(frame: Image.Image, session: dict[str, Any] | None, commentary: str | None) -> Image.Image:
    output = frame.convert("RGBA")
    overlay = Image.new("RGBA", output.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    session = session or {}
    personality = session.get("personality") or {}
    game = session.get("game") or {}
    safe_commentary = _text(commentary or session.get("recent_commentary"), "Waiting for the next certified bad idea.")
    chat_highlights = session.get("chat_highlights") or []
    latest_chat = _text(chat_highlights[-1] if chat_highlights else "", "")

    draw.rectangle((0, 0, FRAME_WIDTH, 86), fill=(6, 10, 18, 214))
    draw.rectangle((0, FRAME_HEIGHT - 118, FRAME_WIDTH, FRAME_HEIGHT), fill=(6, 10, 18, 226))
    draw.rectangle((18, 15, 340, 70), outline=(61, 216, 182, 210), width=2)
    draw.rectangle((358, 15, 850, 70), outline=(255, 201, 87, 210), width=2)
    draw.rectangle((890, 15, FRAME_WIDTH - 18, 70), outline=(117, 164, 255, 210), width=2)

    _draw_badge(draw, (32, 22), "Personality", _text(personality.get("name"), "Idle"))
    _draw_badge(draw, (372, 22), "Game", _text(game.get("title"), "No game selected"))
    stats = (
        f"Time {_session_timer(session)}  "
        f"Games {session.get('games_played', 0)}  "
        f"Deaths {session.get('deaths', 0)}  "
        f"Best {session.get('best_score', 0)}"
    )
    _draw_badge(draw, (904, 22), "Session Stats", stats)

    draw.text((24, FRAME_HEIGHT - 98), "LIVE COMMENTARY", fill=(172, 183, 196, 255), font=SMALL_FONT)
    lines = _wrap_text(draw, safe_commentary, TITLE_FONT, FRAME_WIDTH - 48)
    for index, line in enumerate(lines[:2]):
        draw.text((24, FRAME_HEIGHT - 72 + index * 32), line, fill=(255, 255, 255, 255), font=TITLE_FONT)
    if latest_chat:
        draw.text(
            (FRAME_WIDTH - 430, FRAME_HEIGHT - 34),
            f"CHAT {latest_chat[:46]}",
            fill=(221, 247, 255, 255),
            font=SMALL_FONT,
        )

    return Image.alpha_composite(output, overlay).convert("RGB")


def write_idle_frame(message: str = "Waiting for a stream session.") -> None:
    frame = Image.new("RGB", (FRAME_WIDTH, FRAME_HEIGHT), (8, 10, 14))
    draw = ImageDraw.Draw(frame)
    draw.text((36, 36), "AI Streamer", fill=(255, 255, 255), font=TITLE_FONT)
    draw.text((36, 76), message, fill=(172, 183, 196), font=BODY_FONT)
    _atomic_save(frame, STREAM_FRAME_PATH)


async def current_game_url() -> str | None:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{BACKEND_URL}/api/games/current")
        if response.status_code != 200:
            return None
        return response.json().get("url")


async def current_session_payload() -> dict[str, Any] | None:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{BACKEND_URL}/api/sessions/current")
        if response.status_code != 200:
            return None
        return response.json()


async def read_observation(page) -> dict:
    try:
        body_text = await page.locator("body").inner_text(timeout=2000)
    except Exception:
        body_text = ""
    detected_ui = []
    lowered = body_text.lower()
    if "play" in lowered or "start" in lowered:
        detected_ui.append("start_button")
    if "game over" in lowered:
        detected_ui.append("game_over")
    if "score" in lowered:
        detected_ui.append("score_label")
    return {
        "screenshot_ref": "browser-runner",
        "ocr_text": body_text[:1000],
        "detected_ui": detected_ui,
        "score": 0,
        "deaths": 1 if "game over" in lowered else 0,
        "progress": 0.0,
        "actions": 1,
        "duration": 1,
    }


async def next_action(observation: dict) -> dict | None:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            f"{BACKEND_URL}/api/gameplay/observe",
            json=observation,
        )
        if response.status_code != 200:
            return None
        return response.json().get("action")


async def next_chat_influence() -> dict[str, Any] | None:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(f"{BACKEND_URL}/api/chat/actions/next")
        if response.status_code != 200:
            return None
        payload = response.json()
        return payload if payload.get("action") else None


async def commentate(observation: dict) -> str | None:
    async with httpx.AsyncClient(timeout=10) as client:
        reaction = await client.post(f"{BACKEND_URL}/api/commentary/react", json=observation)
        if reaction.status_code != 200:
            return None
        text = reaction.json().get("text", "")
        if text:
            await client.post(f"{BACKEND_URL}/api/voice/speak", json={"text": text})
            return text
        return None


async def render_stream_frame(page, session: dict[str, Any] | None, commentary: str | None = None) -> None:
    try:
        screenshot = await page.screenshot(type="png")
        frame = _fit_frame(Image.open(BytesIO(screenshot)))
    except Exception:
        frame = Image.new("RGB", (FRAME_WIDTH, FRAME_HEIGHT), (8, 10, 14))
    _atomic_save(_draw_overlay(frame, session, commentary), STREAM_FRAME_PATH)


async def run() -> None:
    write_idle_frame()
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=False, args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1280, "height": 720})
        active_url = None
        last_commentary_at = 0.0
        last_commentary = None
        while True:
            next_url = await current_game_url()
            if next_url and next_url != active_url:
                active_url = next_url
                await page.goto(active_url, wait_until="domcontentloaded", timeout=30000)
            if active_url:
                observation = await read_observation(page)
                action = await next_action(observation)
                chat_action = await next_chat_influence()
                if chat_action and chat_action.get("action") == "request_next_game":
                    async with httpx.AsyncClient(timeout=10) as client:
                        await client.post(f"{BACKEND_URL}/api/games/next")
                elif chat_action and chat_action.get("action") == "request_chaos":
                    await page.keyboard.press("ArrowUp")
                    await page.keyboard.press("Space")
                elif action and action.get("action_type") == "click":
                    await page.mouse.click(640, 360)
                elif action and action.get("target"):
                    await page.keyboard.press(action["target"])
                else:
                    await page.keyboard.press("Space")
                now = time.monotonic()
                if now - last_commentary_at >= COMMENTARY_INTERVAL_SECONDS:
                    last_commentary = await commentate(observation) or last_commentary
                    last_commentary_at = now
                await render_stream_frame(page, await current_session_payload(), last_commentary)
                await asyncio.sleep(1)
            else:
                write_idle_frame()
                await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(run())
