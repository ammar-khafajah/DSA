# Smart City MQTT Project

A local MQTT simulation of smart-city street poles. Each sensor node publishes telemetry to a Mosquitto broker, and the central monitor subscribes to the readings and reports pole status.

## Project files

- `sensor_node.py` — pole/sensor publisher
- `monitor_node.py` — central MQTT subscriber and monitor
- `mosquitto.conf` — local Mosquitto broker configuration
- `requirements.txt` — Python dependencies
- `screenshoot/` — project screenshots

## MQTT communication

| Data | Topic | QoS |
|---|---|---|
| Telemetry | `smartcity/poles/<pole-id>/telemetry` | 1 |
| Pole status | `smartcity/poles/<pole-id>/status` | 1 |

The monitor subscribes with MQTT wildcards:

- `smartcity/poles/+/telemetry`
- `smartcity/poles/+/status`

Example telemetry JSON:

```json
{
  "pole_id": "pole_01",
  "timestamp": "2026-12-17T12:00:00Z",
  "ambient_lux": 450,
  "motion_detected": true,
  "temperature_c": 24.5
}
```

## 1. Install Mosquitto

Open PowerShell:

```powershell
winget install EclipseFoundation.Mosquitto
```

Restart VS Code after installation. If `mosquitto` is not recognized, add its installation directory to your user `PATH`:

```powershell
[Environment]::SetEnvironmentVariable(
  "Path",
  $env:Path + ";C:\Program Files\mosquitto",
  "User"
)
```

## 2. Create a virtual environment

From the project directory:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, permit local scripts for the current session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Start the broker

Run this command in the project directory:

```powershell
mosquitto -c mosquitto.conf -v
```

The broker listens on `localhost:1883` with anonymous access enabled for local testing.

## 5. Start the monitor (role 2)

Open a second terminal, activate the virtual environment, and run:

```powershell
python monitor_node.py
```

Optional parameters:

```powershell
python monitor_node.py --broker localhost --port 1883 --keepalive 10 --offline-timeout 10
```

The monitor:

- connects to the broker and subscribes to all pole telemetry topics;
- subscribes to pole status topics;
- decodes and validates JSON messages;
- prints pole data with a local receive time;
- marks poles as `OFFLINE` after no telemetry update for the configured timeout;
- marks a pole `ONLINE` again when it resumes publishing;
- identifies MQTT messages that use the retained-message flag.

Stop the monitor with `Ctrl+C`.

## 6. Start a sensor/pole

Open another terminal:

```powershell
python sensor_node.py --pole-id pole_01 --keepalive 5
```

The sensor publishes telemetry every two seconds. To test multiple poles in separate terminals:

```powershell
python sensor_node.py --pole-id pole_02
python sensor_node.py --pole-id pole_03
```

## Team responsibilities

1. **Broker and architecture** — broker setup, project structure, shared topics, and JSON format.
2. **Monitor** — wildcard subscriptions, JSON decoding, terminal display, validation, and offline detection.
3. **Sensor/control behavior** — sensor values, retained telemetry, and lighting commands.
4. **Client reliability** — QoS, will/last-will behavior, connection callbacks, and keepalive handling.
5. **Testing and reporting** — online/offline tests, QoS 0/1/2 observations, and final project documentation.










