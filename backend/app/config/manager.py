from __future__ import annotations

from dataclasses import fields
from pathlib import Path
from typing import Any

from app.schemas import (
    DailyPersonalitySchedule,
    HumorLevel,
    PersonalityMode,
    SafetyMode,
    StreamConfig,
)


class ConfigManager:
    def __init__(self, config: StreamConfig):
        config.validate()
        self.config = config

    @classmethod
    def default(cls) -> "ConfigManager":
        return cls(StreamConfig())

    @classmethod
    def from_mapping(cls, payload: dict[str, Any]) -> "ConfigManager":
        return cls(_stream_config_from_mapping(payload))

    @classmethod
    def from_yaml_file(cls, path: str | Path) -> "ConfigManager":
        import yaml

        with Path(path).open("r", encoding="utf-8") as handle:
            payload = yaml.safe_load(handle) or {}
        return cls.from_mapping(payload)

    def update(self, patch: dict[str, Any]) -> StreamConfig:
        merged = self.config.to_dict()
        merged.update(patch)
        self.config = _stream_config_from_mapping(merged)
        self.config.validate()
        return self.config


def _stream_config_from_mapping(payload: dict[str, Any]) -> StreamConfig:
    known = {field.name for field in fields(StreamConfig)}
    filtered = {key: value for key, value in payload.items() if key in known}

    if "daily_personality_schedule" in filtered and isinstance(
        filtered["daily_personality_schedule"], dict
    ):
        filtered["daily_personality_schedule"] = DailyPersonalitySchedule(
            **filtered["daily_personality_schedule"]
        )
    if "personality_mode" in filtered:
        filtered["personality_mode"] = PersonalityMode(filtered["personality_mode"])
    if "humor_level" in filtered:
        filtered["humor_level"] = HumorLevel(filtered["humor_level"])
    if "safety_mode" in filtered:
        filtered["safety_mode"] = SafetyMode(filtered["safety_mode"])

    config = StreamConfig(**filtered)
    config.validate()
    return config
