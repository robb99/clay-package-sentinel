import datetime as dt
import os
import subprocess
from pathlib import Path
from typing import Optional

import requests

from .config import Actions, NotifyServiceAction, PersistentNotificationAction, VoiceAnnouncementAction


class ActionError(RuntimeError):
    pass


def _load_token() -> str:
    token = os.getenv("HA_TOKEN")
    if token:
        return token.strip()
    token_path = os.getenv("HA_TOKEN_PATH")
    if token_path:
        with open(token_path, "r", encoding="utf-8") as handle:
            return handle.read().strip()
    raise ActionError("HA_TOKEN or HA_TOKEN_PATH must be set")


def _get_ha_url() -> str:
    ha_url = os.getenv("HA_URL")
    if not ha_url:
        raise ActionError("HA_URL must be set")
    return ha_url.rstrip("/")


def _ha_headers() -> dict:
    return {"Authorization": f"Bearer {_load_token()}", "Content-Type": "application/json"}


def _call_service(domain: str, service: str, payload: dict) -> None:
    url = f"{_get_ha_url()}/api/services/{domain}/{service}"
    response = requests.post(url, json=payload, headers=_ha_headers(), timeout=15)
    if response.status_code >= 300:
        raise ActionError(f"HA service call failed ({response.status_code}): {response.text}")


def run_persistent_notification(action: PersistentNotificationAction) -> None:
    _call_service("persistent_notification", "create", {"title": action.title, "message": action.message})


def _parse_notify_service(service: str) -> tuple[str, str]:
    if "/" in service:
        domain, name = service.split("/", 1)
        return domain, name
    if "." in service:
        domain, name = service.split(".", 1)
        return domain, name
    return "notify", service


def run_notify_service(action: NotifyServiceAction) -> None:
    domain, service = _parse_notify_service(action.service)
    _call_service(domain, service, {"message": action.message})


def run_voice_announcement(action: VoiceAnnouncementAction) -> None:
    command = [action.command_path, action.message]
    subprocess.run(command, check=True)


def capture_snapshot(camera_entity_id: str, save_dir: str) -> Optional[str]:
    if not camera_entity_id:
        raise ActionError("camera_entity_id is required for snapshot capture")
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    url = f"{_get_ha_url()}/api/camera_proxy/{camera_entity_id}"
    response = requests.get(url, headers={"Authorization": f"Bearer {_load_token()}"}, timeout=20)
    if response.status_code >= 300:
        raise ActionError(f"Snapshot fetch failed ({response.status_code}): {response.text}")
    timestamp = dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    filename = save_path / f"snapshot_{timestamp}.jpg"
    with open(filename, "wb") as handle:
        handle.write(response.content)
    return str(filename)


def run_actions(actions: Actions, camera_entity_id: Optional[str]) -> dict:
    results = {}

    if actions.save_snapshot_dir:
        if not camera_entity_id:
            raise ActionError("camera_entity_id is required when save_snapshot_dir is set")
        results["snapshot"] = capture_snapshot(camera_entity_id, actions.save_snapshot_dir)

    if actions.ha_persistent_notification:
        run_persistent_notification(actions.ha_persistent_notification)
        results["persistent_notification"] = True

    if actions.ha_notify_service:
        run_notify_service(actions.ha_notify_service)
        results["notify_service"] = True

    if actions.voice_announcement:
        run_voice_announcement(actions.voice_announcement)
        results["voice_announcement"] = True

    return results
