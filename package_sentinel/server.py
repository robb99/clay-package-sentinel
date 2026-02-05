from typing import Any, Dict

from fastapi import FastAPI, Header, HTTPException, Request

from .actions import ActionError, run_actions
from .config import Config, load_config
from .rules import matches_rule


def create_app(config: Config) -> FastAPI:
    app = FastAPI(title="Package Sentinel")

    @app.post("/webhook")
    async def webhook(request: Request, ping_token: str | None = Header(default=None, alias=config.ping_token_header.name)):
        if ping_token != config.ping_token_header.value:
            raise HTTPException(status_code=401, detail="Unauthorized")

        try:
            payload: Dict[str, Any] = await request.json()
        except Exception:
            payload = {}

        should_run = any(matches_rule(rule, payload) for rule in config.rules)
        if not should_run:
            return {"status": "ignored"}

        try:
            results = run_actions(config.actions, config.camera_entity_id)
        except ActionError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        return {"status": "ok", "results": results}

    return app


def load_app(config_path: str) -> FastAPI:
    config = load_config(config_path)
    return create_app(config)
