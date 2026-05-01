from __future__ import annotations

from app.agents.discovery import GameAdmissionGate, GameDiscoveryAgent
from app.config.manager import ConfigManager
from app.repository import StreamRepository
from app.session.orchestrator import SessionOrchestrator
from app.twitch.influence import ChatInfluenceQueue


class AppState:
    def __init__(self):
        self.config_manager = ConfigManager.default()
        self.repository = StreamRepository()
        self.chat_influence = ChatInfluenceQueue()
        self._build_orchestrator()

    def _build_orchestrator(self) -> None:
        config = self.config_manager.config
        gate = GameAdmissionGate(
            blocked_websites=config.blocked_websites,
            allowed_websites=config.allowed_websites,
        )
        discovery = GameDiscoveryAgent(gate=gate)
        self.orchestrator = SessionOrchestrator(config=config, discovery=discovery)

    def update_config(self, patch: dict[str, object]):
        config = self.config_manager.update(patch)
        self._build_orchestrator()
        return config


state = AppState()
