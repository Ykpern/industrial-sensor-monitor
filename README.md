# Industrial Sensor Monitor

A good alarm model distinguishes a sustained deviation from one anomalous reading. This exercise demonstrates threshold persistence and clearance on synthetic industrial sensor values.

[![Tests](https://github.com/Ykpern/industrial-sensor-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/industrial-sensor-monitor/actions/workflows/tests.yml)

## Different alarm histories in one sample stream

Temperature breaches its limit twice and then returns to normal; vibration has a separate later consecutive run. Both channels have confirmed alarms, but only vibration is active at the end.

| Evidence in report | Observed value |
| --- | --- |
| Core confirmed channels (`sensors_with_confirmed_alarm`) | `["temp", "vibration"]` |
| Channels active at the end (`engineering_analysis.active`) | `["vibration"]` |
| Per-channel streak and transition records (`engineering_analysis.channels`) | Object with `temp`, `vibration` |

`limits` names channel thresholds, `consecutive` defines the sample streak, and `samples` carries channel readings.

Input from [`examples/scenario.json`](examples/scenario.json):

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

## Confirmation and clearing are per channel

The alarm rules compare sensor readings to limits. The session workflow tracks repeated exceedances. The lifecycle analysis holds per-channel streak and active state, emits activation after the configured number of consecutive breaches, and clears on a normal reading.

Keep streak and active state independently for each sensor. A normal reading resets the streak and clears an active condition; mixing channels would create false confirmations.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`alarm_rules.py`](alarm_rules.py) | Evaluate threshold breaches | `alarms` |
| [`alarm_session.py`](alarm_session.py) | Activated and cleared alarms (scenario orchestration) | `base_run`, `run` |
| [`alarm_lifecycle.py`](alarm_lifecycle.py) | Maintain alarm lifecycle | `analyze` |

## Boundaries of the checks

This is not a safety-rated alarm, plant monitoring system or fault diagnosis. Real alarm rationalization and fail-safe behavior require separate design.

## Reproduce this review

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/industrial-sensor-monitor.git
cd industrial-sensor-monitor
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Verification and regression cases

[`test_alarm_lifecycle.py`](test_alarm_lifecycle.py) checks the sample invariants, including:

```python
self.assertIn('vibration', report['active'])
self.assertFalse(report['channels']['temp']['active'])
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_alarm_rules.py
python test_alarm_session.py
python test_server.py
python test_alarm_lifecycle.py
python test_client.py
python test_batch_runner.py
```

## Change a validation case

Insert a normal reading in a sustained breach and inspect the activation and clearance transitions.

<details>
<summary>Inspect a scenario locally — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
