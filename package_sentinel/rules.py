from typing import Any, Dict, Optional

from .config import Rule


def extract_entity_id(payload: Dict[str, Any]) -> Optional[str]:
    if not isinstance(payload, dict):
        return None
    if payload.get("entity_id"):
        return payload.get("entity_id")
    data = payload.get("data")
    if isinstance(data, dict) and data.get("entity_id"):
        return data.get("entity_id")
    return None


def extract_event_type(payload: Dict[str, Any]) -> Optional[str]:
    if not isinstance(payload, dict):
        return None
    if payload.get("event_type"):
        return payload.get("event_type")
    event = payload.get("event")
    if isinstance(event, dict) and event.get("event_type"):
        return event.get("event_type")
    return None


def matches_rule(rule: Rule, payload: Dict[str, Any]) -> bool:
    entity_id = extract_entity_id(payload)
    event_type = extract_event_type(payload)

    if rule.entity_id and entity_id != rule.entity_id:
        return False
    if rule.event_type and event_type != rule.event_type:
        return False
    if not rule.entity_id and not rule.event_type:
        return False
    return True
