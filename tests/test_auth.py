from fastapi.testclient import TestClient

from package_sentinel.config import Actions, AuthHeader, Config, Rule
from package_sentinel.server import create_app


def test_header_auth() -> None:
    config = Config(
        ping_token_header=AuthHeader(name="X-Ping-Token", value="secret"),
        rules=[Rule(entity_id="binary_sensor.package")],
        actions=Actions(),
    )
    app = create_app(config)
    client = TestClient(app)

    response = client.post("/webhook", json={"entity_id": "binary_sensor.package"})
    assert response.status_code == 401

    response = client.post(
        "/webhook",
        json={"entity_id": "binary_sensor.package"},
        headers={"X-Ping-Token": "secret"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
