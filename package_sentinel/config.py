import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import yaml


@dataclass
class Rule:
    entity_id: Optional[str] = None
    event_type: Optional[str] = None


@dataclass
class AuthHeader:
    name: str
    value: str


@dataclass
class PersistentNotificationAction:
    title: str
    message: str


@dataclass
class NotifyServiceAction:
    service: str
    message: str


@dataclass
class VoiceAnnouncementAction:
    message: str
    command_path: str = "/Users/clay/clawd/tools/clay_voice.py"


@dataclass
class Actions:
    ha_persistent_notification: Optional[PersistentNotificationAction] = None
    ha_notify_service: Optional[NotifyServiceAction] = None
    voice_announcement: Optional[VoiceAnnouncementAction] = None
    save_snapshot_dir: Optional[str] = None


@dataclass
class Config:
    listen_host: str = "0.0.0.0"
    listen_port: int = 8080
    ping_token_header: AuthHeader = field(default_factory=lambda: AuthHeader("X-Ping-Token", ""))
    rules: List[Rule] = field(default_factory=list)
    camera_entity_id: Optional[str] = None
    actions: Actions = field(default_factory=Actions)


class ConfigError(RuntimeError):
    pass


def _load_yaml(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ConfigError("Config root must be a mapping.")
    return data


def _require_map(parent: Dict[str, Any], key: str) -> Dict[str, Any]:
    value = parent.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ConfigError(f"{key} must be a mapping")
    return value


def _parse_rules(raw_rules: Any) -> List[Rule]:
    if raw_rules is None:
        return []
    if not isinstance(raw_rules, list):
        raise ConfigError("rules must be a list")
    rules: List[Rule] = []
    for idx, item in enumerate(raw_rules):
        if not isinstance(item, dict):
            raise ConfigError(f"rules[{idx}] must be a mapping")
        rules.append(Rule(entity_id=item.get("entity_id"), event_type=item.get("event_type")))
    return rules


def load_config(path: str) -> Config:
    data = _load_yaml(path)

    header = _require_map(data, "ping_token_header")
    header_name = header.get("name", "X-Ping-Token")
    header_value = header.get("value")
    if not header_value:
        raise ConfigError("ping_token_header.value is required")

    actions_raw = _require_map(data, "actions")

    pn_raw = _require_map(actions_raw, "ha_persistent_notification")
    pn_action = None
    if pn_raw:
        title = pn_raw.get("title")
        message = pn_raw.get("message")
        if not title or not message:
            raise ConfigError("ha_persistent_notification requires title and message")
        pn_action = PersistentNotificationAction(title=title, message=message)

    notify_raw = _require_map(actions_raw, "ha_notify_service")
    notify_action = None
    if notify_raw:
        service = notify_raw.get("service")
        message = notify_raw.get("message")
        if not service or not message:
            raise ConfigError("ha_notify_service requires service and message")
        notify_action = NotifyServiceAction(service=service, message=message)

    voice_raw = _require_map(actions_raw, "voice_announcement")
    voice_action = None
    if voice_raw:
        message = voice_raw.get("message")
        command_path = voice_raw.get("command_path", "/Users/clay/clawd/tools/clay_voice.py")
        if not message:
            raise ConfigError("voice_announcement requires message")
        voice_action = VoiceAnnouncementAction(message=message, command_path=command_path)

    actions = Actions(
        ha_persistent_notification=pn_action,
        ha_notify_service=notify_action,
        voice_announcement=voice_action,
        save_snapshot_dir=actions_raw.get("save_snapshot_dir"),
    )

    return Config(
        listen_host=data.get("listen_host", "0.0.0.0"),
        listen_port=int(data.get("listen_port", 8080)),
        ping_token_header=AuthHeader(name=header_name, value=header_value),
        rules=_parse_rules(data.get("rules")),
        camera_entity_id=data.get("camera_entity_id"),
        actions=actions,
    )


def env_or_default(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.getenv(name)
    if value:
        return value
    return default
