# 2026-12-01 - PlatformIO build migration

Added independent bridge/classroom_node PlatformIO projects with Arduino framework,
shared pinned core/dependencies and unmodified OhStem sample board/variant with source
commit/checksums. C++ entry points retain existing .ino logic and expose dependencies
for LDF. Build helper now uses PlatformIO; Windows build/upload/monitor steps are in
PLATFORMIO_BUILD.md. Both default firmware builds pass; 68 software tests still pass.
No additional Gateway/CoreIOT/N06 runtime changes, upload, commit or push performed.

## 2026-12-01 - two-node migration

Bridge + classroom_node replace separate sensor/actuator roles. One classroom-node-01
child combines sensing and controls; local legacy command aliases remain. Added
capabilities/demo provenance, RGB, firmware error messages, mixed-output guard,
expanded regression tests and migration contract. Flask routes, EventEngine and
EventStore are unchanged. Firmware compile, hardware and live cloud remain unverified.

## Historical implementation log (superseded topology)

# Implementation file inventory

All paths are relative to the project root. Existing package structure, Room-A / Room-B
identities, Serial baudrate, entry point and existing REST route names are retained.

| Files created/modified | Main change |
|---|---|
| gateway/smart_classroom/settings.py | Runtime environment loading/aliases, validation, secure defaults |
| gateway/smart_classroom/protocol.py (new) | Bounded v1 schema/serialization/provenance |
| gateway/smart_classroom/core.py | Device manager, offline/reconnect, coordination and AUTO policy |
| gateway/smart_classroom/command_service.py (new) | Persistent command lifecycle, ACK/retry/timeout |
| gateway/smart_classroom/event_engine.py (new) | Threshold hysteresis and event transitions |
| gateway/smart_classroom/storage.py | Additive schema v1, history/settings/commands/event lifecycle |
| gateway/smart_classroom/transports.py | Bounded Serial reconnect and deterministic simulator/faults |
| gateway/smart_classroom/mqtt_gateway.py | Child API registration/PUBACK, attributes/presence, final RPC results |
| gateway/smart_classroom/main.py | Runtime composition, worker lifecycle and maintenance |
| gateway/smart_classroom/webapp.py | Expanded REST, validation, same-origin write checks |
| web/templates/index.html, web/static/style.css, web/static/app.js | Five-section responsive local dashboard |
| firmware/{bridge,sensor_node,actuator_node}/*.ino | Three roles, shared protocol, queued unicast, ACK/dedup |
| firmware/common/{Config,Protocol,ProtocolRules,Sensors,ActuatorState}.h (new) | Configurable hardware, bounded radio, optional drivers, portable rules |
| firmware/common/config.local.example.h (new) | Safe MAC/GPIO configuration template |
| firmware/tests/protocol_rules_test.cpp (new) | Portable native assertions; execution requires host compiler |
| tests/test_gateway.py, tests/test_faults.py (new) | Expanded software and fault regression suite |
| scripts/prepare_firmware.py, build_firmware.ps1 (new) | Stage/build all Arduino targets |
| scripts/run_demo.ps1 (new), run_demo.sh | Explicit local demo, MQTT disabled |
| scripts/smoke_demo.py (new) | Reproducible local smoke verification |
| .env.example, .gitignore, requirements-tested.txt (new), README.md | Configuration, ignores, tested versions and usage |
| docs/IMPLEMENTATION_PLAN.md (new), ARCHITECTURE.md (new) | Audit, gaps, architecture |
| docs/HARDWARE_SETUP.md (new), PIN_MAPPING.md (new), COMMUNICATION_PROTOCOL.md (new) | Build/electrical configuration and wire contract |
| docs/COREIOT_SETUP.md, GATEWAY_MQTT_API.md (new), RULECHAIN_SETUP.md (new) | Tenant/manual integration guides and actual API schemas |
| docs/TEST_PLAN.md (new), TEST_RESULTS.md (new), DEMO_SCRIPT.md (new) | Validation procedure, observed results and demo |
| docs/GRADING_MAPPING.md (new), REPORT_OUTLINE.md (new), CHANGELOG.md (new) | Honest evidence/status table, report scaffold and inventory |
| docs/HARDWARE.md, PROJECT_PLAN.md | Marked as historical starter assessments |

Generated local artifacts: `.venv/`, `build/arduino/`, runtime `data/demo.sqlite3`
and pytest caches. They are ignored; no live token, local MAC map or `.env` was added.
No git commits were created because the extracted workspace has no repository metadata.
