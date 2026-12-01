# Two-node migration checklist

Target: exactly two YoloUNO boards: USB `bridge-node-01` infrastructure and one
`classroom-node-01` combining sensors and outputs. No relay or new hardware required.

- [x] Inspect existing firmware, protocol, Gateway, MQTT, dashboard, events, SQLite and tests.
- [x] Preserve existing work (Git clean before migration; analysis test artifacts only).
- [x] Replace separate sensor/actuator firmware with classroom_node; retain bridge.
- [x] Preserve v1 framing, command IDs, ACK/retry and 250-byte limit.
- [x] Use one combined identity in Gateway, simulator and cloud; no synthetic children.
- [x] Keep Flask routes, event engine and database schema; document compatibility.
- [x] Add capability/provenance reporting and configurable, disabled-by-default pins.
- [x] Update tests, smoke demo and two-target build scripts.
- [x] Run available software checks and record firmware/toolchain blockers honestly.
- [x] Update hardware, CoreIOT, grading and integration documentation.
- [ ] Physical bench validation and live CoreIOT evidence (external, not yet available).

No AGENTS.md was found in the project. Existing 35 tests passed before modification.
The historical section in TEST_RESULTS.md predates this migration and is not hardware proof.

## Changed files

- Firmware: bridge/bridge.ino; new classroom_node/classroom_node.ino; common/Config.h,
  config.local.example.h, Protocol.h, Sensors.h, ActuatorState.h;
  tests/protocol_rules_test.cpp. Removed obsolete sensor_node and actuator_node sketches.
- Gateway: new identity.py; core.py, protocol.py, transports.py, command_service.py,
  mqtt_gateway.py. EventEngine, EventStore, Flask routes, settings and startup stay intact.
- Small dashboard integration: web/static/app.js and web/templates/index.html (same
  pages, combined identity, capability-aware controls and stale-data labels).
- Tooling/tests: scripts/prepare_firmware.py, build_firmware.ps1, smoke_demo.py;
  tests/test_gateway.py, test_faults.py, new test_two_node.py; pytest.ini; .gitignore.
- Docs/config: README.md, config/device_inventory.csv; ARCHITECTURE,
  COMMUNICATION_PROTOCOL, HARDWARE_SETUP, PIN_MAPPING, HARDWARE, COREIOT_SETUP,
  GATEWAY_MQTT_API, RULECHAIN_SETUP, GRADING_MAPPING, TEST_PLAN, TEST_RESULTS,
  DEMO_SCRIPT, TWO_NODE_MIGRATION and new TWO_NODE_INTEGRATION_CONTRACT.
  PROJECT_PLAN/IMPLEMENTATION_PLAN/CHANGELOG are marked as historical; REPORT_OUTLINE
  corrects the Git-metadata note. No commit, push or tenant changes were performed.

## Validation / readiness

Update after PlatformIO migration: both independent firmware projects now compile
successfully using the vendor yolo_uno board/variant and pinned Arduino core 3.0.7.
The missing-toolchain/compile blocker in the earlier note below is superseded.
68 regression tests still pass. Real upload/radio/LED and live cloud remain pending.
See PLATFORMIO_BUILD.md and the latest TEST_RESULTS.md section.

68 tests passed; smoke demo confirms 2 boards / 1 child / ACK success; JS syntax and
firmware staging passed. Build script was executed and explicitly stopped for missing
Arduino CLI. No Arduino/PlatformIO or host C++ compiler is on PATH; physical GPIO and
exact board profile are unverified. T06 remains source/bench pending, T08 is software
tested with physical path pending, T15 is mock-tested with live CoreIOT pending.
See TEST_RESULTS.md for commands, observations and outstanding evidence gates.
