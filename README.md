# clay-package-sentinel

Event-driven package delivery alert pipeline for Home Assistant.

## Features
- FastAPI webhook server for Home Assistant automations.
- Header token auth for all webhook requests.
- Rule matching by `entity_id` and/or `event_type`.
- Snapshot capture from a Home Assistant camera proxy.
- Actions: persistent notification, notify service, voice announcement.

## Dependencies
Minimal Python deps:
- fastapi
- uvicorn
- pyyaml
- requests
- pytest (tests)
- httpx (FastAPI TestClient)

Install:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run tests:

```bash
python -m pytest -q
```

## Configuration
Default config path: `./config.yaml`

```yaml
listen_host: 0.0.0.0
listen_port: 8080

ping_token_header:
  name: X-Ping-Token
  value: "change-me"

rules:
  - entity_id: binary_sensor.front_door_package
    event_type: package_detected

camera_entity_id: camera.front_door

actions:
  ha_persistent_notification:
    title: "Package detected"
    message: "A package was detected at the front door."
  ha_notify_service:
    service: notify.mobile_app_my_phone
    message: "Package detected at the front door."
  voice_announcement:
    message: "Package detected at the front door."
    command_path: /Users/clay/clawd/tools/clay_voice.py
  save_snapshot_dir: /tmp/package_sentinel_snapshots
```

### Environment variables
- `HA_URL`: Base URL for Home Assistant (required for snapshot and service calls).
- `HA_TOKEN`: Long-lived access token for Home Assistant.
- `HA_TOKEN_PATH`: Path to a file containing the token (used if `HA_TOKEN` is not set).

## Running
CLI:

```bash
python -m package_sentinel --config ./config.yaml
```

Wrapper script:

```bash
python tools/clay_package_sentinel.py --config ./config.yaml
```

## Home Assistant automation example

Home Assistant doesn’t have a built-in “call arbitrary webhook with headers” service by default, so the simplest approach is:
1) add a `rest_command` (one-time)
2) call it from an automation when your package sensor/detection fires

### 1) `rest_command` (in HA config)
Add something like this to `configuration.yaml` (or wherever you keep rest_commands), then reload YAML config:

```yaml
rest_command:
  clay_package_sentinel:
    url: "http://<server-ip>:8080/webhook"
    method: POST
    headers:
      X-Ping-Token: "change-me"
      Content-Type: "application/json"
    payload: '{{ payload }}'
```

### 2) Automation

```yaml
alias: Package detected → Clay Package Sentinel
trigger:
  - platform: state
    entity_id: binary_sensor.front_door_package
    to: "on"
action:
  - service: rest_command.clay_package_sentinel
    data:
      payload: >
        {"entity_id": "binary_sensor.front_door_package", "event_type": "package_detected"}
```

Tip: If you’re triggering off a Unifi Protect smart detection event instead of a binary_sensor, change the trigger and payload accordingly.

## systemd example (Linux VM)

```ini
[Unit]
Description=Package Sentinel webhook
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/clay-package-sentinel
Environment=HA_URL=http://homeassistant.local:8123
Environment=HA_TOKEN=YOUR_TOKEN
ExecStart=/opt/clay-package-sentinel/.venv/bin/python -m package_sentinel --config /opt/clay-package-sentinel/config.yaml
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

## macOS launchd example

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
  <dict>
    <key>Label</key>
    <string>com.clay.package-sentinel</string>
    <key>ProgramArguments</key>
    <array>
      <string>/Users/clay/clay-package-sentinel/.venv/bin/python</string>
      <string>-m</string>
      <string>package_sentinel</string>
      <string>--config</string>
      <string>/Users/clay/clay-package-sentinel/config.yaml</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/clay/clay-package-sentinel</string>
    <key>EnvironmentVariables</key>
    <dict>
      <key>HA_URL</key>
      <string>http://homeassistant.local:8123</string>
      <key>HA_TOKEN</key>
      <string>YOUR_TOKEN</string>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/package_sentinel.out</string>
    <key>StandardErrorPath</key>
    <string>/tmp/package_sentinel.err</string>
  </dict>
</plist>
```

Load with:

```bash
launchctl load ~/Library/LaunchAgents/com.clay.package-sentinel.plist
```
