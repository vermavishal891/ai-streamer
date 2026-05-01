from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timezone


@dataclass(slots=True)
class ChatInfluenceAction:
    action: str
    user_login: str
    message: str
    created_at: datetime

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["created_at"] = self.created_at.isoformat()
        return payload


class ChatInfluenceQueue:
    allowed_actions = {
        "request_next_game": "Chat requested a game swap.",
        "request_chaos": "Chat requested safe chaos.",
    }

    def __init__(
        self,
        max_size: int = 20,
        clock: Callable[[], datetime] | None = None,
    ):
        self.max_size = max(1, max_size)
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self._queue: deque[ChatInfluenceAction] = deque()

    def enqueue(self, action: str | None, user_login: str) -> dict[str, object] | None:
        if action not in self.allowed_actions:
            return None
        while len(self._queue) >= self.max_size:
            self._queue.popleft()
        item = ChatInfluenceAction(
            action=action,
            user_login=user_login,
            message=self.allowed_actions[action],
            created_at=self.clock(),
        )
        self._queue.append(item)
        return item.to_dict()

    def pop_next(self) -> dict[str, object]:
        if not self._queue:
            return {"action": None}
        return self._queue.popleft().to_dict()

    def snapshot(self) -> dict[str, int]:
        return {"queued_actions": len(self._queue)}
