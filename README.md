# Industrial Sensor Monitor

[![Tests](https://github.com/Ykpern/industrial-sensor-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/industrial-sensor-monitor/actions/workflows/tests.yml)

A good alarm model distinguishes a sustained deviation from one anomalous reading. This exercise demonstrates threshold persistence and clearance on synthetic industrial sensor values.

## How it works

The alarm rules compare sensor readings to limits. The session workflow tracks repeated exceedances. The lifecycle analysis holds per-channel streak and active state, emits activation after the configured number of consecutive breaches, and clears on a normal reading.

### Alarm activation and clearance

For each named channel, the lifecycle model tracks streak and active state rather than raising an alarm for every threshold crossing.

```mermaid
flowchart TD
    A["Sensor limits and readings"] --> B["Read next channel sample"]
    B --> C{"Reading exceeds limit?"}
    C -->|Yes| D["Increment breach streak"]
    D --> E{"Streak sufficient and alarm inactive?"}
    E -->|Yes| F["Activate and record event"]
    E -->|No| G["Preserve current alarm"]
    C -->|No| H["Reset breach streak"]
    H --> I{"Alarm active?"}
    I -->|Yes| J["Clear and record event"]
    I -->|No| G
    F --> K{"More channels or samples?"}
    J --> K
    G --> K
    K -->|Yes| B
    K -->|No| L["Return channel histories and active alarms"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/industrial-sensor-monitor.git
cd industrial-sensor-monitor
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`limits` names channel thresholds, `consecutive` defines the sample streak, and `samples` carries channel readings.

| Field | Shape in the fixture |
| --- | --- |
| `limits` | object (2 keys) |
| `consecutive` | integer |
| `samples` | array (4 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "limits": {
    "temp": 80,
    "vibration": 5
  },
  "consecutive": 2,
  "samples": [
    {
      "temp": 81,
      "vibration": 6
    },
    {
      "temp": 82,
      "vibration": 1
    },
    {
      "temp": 79,
      "vibration": 6
    },
    {
      "temp": 80,
      "vibration": 6
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `sensors_with_confirmed_alarm` | Core confirmed channels | `["temp", "vibration"]` |
| `engineering_analysis.active` | Channels active at the end | `["vibration"]` |
| `engineering_analysis.channels` | Per-channel streak and transition records | Object with `temp`, `vibration` |

The `engineering_analysis` section comes from `alarm_lifecycle.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Insert a normal reading in a sustained breach and inspect the activation and clearance transitions.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`alarm_rules.py`](alarm_rules.py) | Evaluate threshold breaches. |
| [`alarm_session.py`](alarm_session.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`alarm_lifecycle.py`](alarm_lifecycle.py) | Maintain alarm lifecycle. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `alarm_lifecycle.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_alarm_lifecycle.py`](test_alarm_lifecycle.py) pins the following sample expectations (excerpt):

```python
self.assertIn('vibration', report['active'])
self.assertFalse(report['channels']['temp']['active'])
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_alarm_rules.py
python test_alarm_session.py
python test_server.py
python test_alarm_lifecycle.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

This is not a safety-rated alarm, plant monitoring system or fault diagnosis. Real alarm rationalization and fail-safe behavior require separate design.
