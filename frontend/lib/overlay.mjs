export function formatTimer(totalSeconds) {
  const safeSeconds = Math.max(0, Number(totalSeconds) || 0);
  const hours = Math.floor(safeSeconds / 3600);
  const minutes = Math.floor((safeSeconds % 3600) / 60);
  const seconds = Math.floor(safeSeconds % 60);
  return [hours, minutes, seconds]
    .map((value) => String(value).padStart(2, "0"))
    .join(":");
}

export function overlayViewModel(payload = {}, elapsedSeconds = 0) {
  const personalityName = payload.personality?.name ?? "Booting Personality";
  const gameTitle = payload.game?.title ?? "Finding Game";
  const gamesPlayed = payload.games_played ?? 0;
  const deaths = payload.deaths ?? 0;
  const bestScore = payload.best_score ?? 0;
  const chatHighlights = Array.isArray(payload.chat_highlights)
    ? payload.chat_highlights.slice(-3)
    : [];

  return {
    status: payload.status ?? "idle",
    personalityName,
    gameTitle,
    timer: formatTimer(elapsedSeconds),
    recentCommentary:
      payload.recent_commentary ||
      "Loading up the stream brain. Confidence is assembling itself from spare parts.",
    stats: `${gamesPlayed} games | ${deaths} deaths | best ${bestScore}`,
    chatHighlights,
  };
}

export function shouldSpeakCommentary(previousCommentary, nextCommentary) {
  const previous = String(previousCommentary || "").trim();
  const next = String(nextCommentary || "").trim();
  return Boolean(next) && next !== previous;
}
