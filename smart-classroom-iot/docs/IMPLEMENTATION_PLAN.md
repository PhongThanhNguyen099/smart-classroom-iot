> Historical starter audit. Current two-board architecture and completed migration:
> [TWO_NODE_MIGRATION.md](TWO_NODE_MIGRATION.md), [ARCHITECTURE.md](ARCHITECTURE.md).
> Historical roles below are superseded and are not current hardware requirements.

# Audit and implementation plan

Audit date: 2026-11-09. The extracted project is one directory below the workspace;
there is no Git metadata. All 26 starter files were inspected. No project AGENTS.md
was found. Existing routes, Room-A / Room-B IDs and package structure are retained.

| Component | Starter finding | Implementation work |
|---|---|---|
| Firmware | Broadcast JSON, fake sensor data, no ACK; work inside Wi-Fi callback | Shared bounded protocol, queued receive, configurable MAC/pins, heartbeat, retry, deduplicated ACK |
| Python | Basic state, queue-only commands; configuration evaluated at import | Strict protocol, runtime config, tracked commands, retry/timeout, simulator fault controls |
| MQTT | Correct basic topics; reply incorrectly represents dispatch as success | PUBACK registration gate, reconnect, attributes/disconnect, final ACK-based RPC replies |
| Storage/events | Events only; two conditions; no lifecycle | Additive SQLite migrations, telemetry/commands/settings, hysteresis, event ACK/resolution |
| Web | Two cards and unfiltered log | Responsive overview, device control, history charts, filters, event actions, settings |
| Tests | Two basic tests | Unit and mocked integration tests covering failure paths and persistence |
| Docs | Three preliminary guides | Protocol/build/config/CoreIOT/rulechain/demo/evidence/report guides |

Execution order: protocol/config and storage -> device/event/command services ->
transports and MQTT -> web -> firmware -> tests, runnable smoke demo and docs.
Preserve legacy entry point and API paths; command POST now returns HTTP 202 while
pending, and clients inspect the command ID for the final execution result.

External gates: actual module availability/pinout, physical boards, ESP32 build
toolchain, CoreIOT endpoint/token, tenant version and notification channel access.
Simulation and mocks can validate software behavior, not those external gates.
