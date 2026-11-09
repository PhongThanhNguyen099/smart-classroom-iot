# Executed software validation — 2026-11-09

Environment: Windows PowerShell, Python 3.14.7 (64-bit), isolated `.venv`.
Installed requirements-dev successfully after sandbox elevation was granted.
Resolved packages: Flask 3.1.3, paho-mqtt 2.2.0, pyserial 3.5,
python-dotenv 1.2.4, pytest 9.2.0. See requirements-tested.txt for the complete set.

| Executed command / check | Observed result | Scope |
|---|---|---|
| `.venv/Scripts/python.exe -m pytest -q --tb=short` | 35 passed, 7.71 seconds (final run) | Protocol/state/commands/events/SQLite/Flask/Serial/MQTT mocks |
| `.venv/Scripts/python.exe scripts/smoke_demo.py` | HTTP 200, 2 simulated devices, ACK success, 4 events, 6 history rows | In-process end-to-end software only |
| `.venv/Scripts/python.exe scripts/prepare_firmware.py` | Three Arduino sketch directories staged | Source packaging only |
| `node --check web/static/app.js` | Exit 0 | Syntax only, no DOM/browser test |
| Start `python -m smart_classroom.main` with simulation and MQTT disabled | Flask listening at 127.0.0.1:5000 | Actual startup succeeded |
| HTTP request to running `/` and `/api/status` | HTTP 200, simulation=true, transport=simulation, mqtt=disabled | Actual localhost server, not just Flask test client |
| Actual HTTP POST `/api/command` then GET command status | 202 accepted, then success, 1 attempt, simulated=true | Actual server + simulator worker ACK path |

The first sandbox test run failed to create pytest temporary/cache directories
(WinError 5), before 19 test fixtures could run. Re-running with approved permissions
resolved it; the expanded suite passed. No application failure was hidden as a pass.

Browser visual QA was attempted but the computer-use tool stopped because it could
not confidently identify Chrome's URL. No screenshot, responsive visual inspection,
or browser interaction result is claimed. Complete the manual checklist in TEST_PLAN.md.

Unavailable/external: Arduino CLI, PlatformIO and host C++ compiler were not found;
neither ESP32 targets nor the supplied native C++ rules test were compiled/executed.
No boards, verified GPIO/module mapping or CoreIOT credentials were provided. No
physical radio/sensor/actuator/cloud RuleChain/notification delivery results exist.
MQTT tests exercise actual parser/serializer/client orchestration against a fake
client, not a remote broker. No real latency, packet-loss or rubric score is reported.

Software interfaces and simulation are ready for the documented integration steps;
full hardware readiness remains conditional on compilation and bench validation.
The temporary Flask verification process was stopped after the HTTP checks. Start
it again with the README command to review the dashboard.
