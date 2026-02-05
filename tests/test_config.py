from pathlib import Path

from package_sentinel.config import ConfigError, load_config


def test_load_config(tmp_path: Path) -> None:
    config_text = """
listen_host: 127.0.0.1
listen_port: 9000
ping_token_header:
  name: X-Test-Token
  value: secret
rules:
  - entity_id: binary_sensor.package
    event_type: package_detected
camera_entity_id: camera.front_door
actions:
  ha_persistent_notification:
    title: Package detected
    message: Package detected at the door
"""
    config_path = tmp_path / "config.yaml"
    config_path.write_text(config_text, encoding="utf-8")

    config = load_config(str(config_path))
    assert config.listen_host == "127.0.0.1"
    assert config.listen_port == 9000
    assert config.ping_token_header.name == "X-Test-Token"
    assert config.ping_token_header.value == "secret"
    assert config.rules[0].entity_id == "binary_sensor.package"
    assert config.rules[0].event_type == "package_detected"
    assert config.camera_entity_id == "camera.front_door"


def test_missing_header_value(tmp_path: Path) -> None:
    config_text = """
listen_host: 127.0.0.1
listen_port: 9000
ping_token_header:
  name: X-Test-Token
rules: []
"""
    config_path = tmp_path / "config.yaml"
    config_path.write_text(config_text, encoding="utf-8")

    try:
        load_config(str(config_path))
    except ConfigError as exc:
        assert "ping_token_header.value" in str(exc)
    else:
        raise AssertionError("Expected ConfigError")
