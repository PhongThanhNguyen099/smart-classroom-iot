# Architecture - two physical boards

```text
CoreIOT (one classroom child, dashboard, RuleChain, notifications)
    <-> ThingsBoard Gateway MQTT API
Python SmartRoom <-> Flask dashboard / existing REST APIs
    <-> SQLite events, telemetry, commands, settings
    <-> bounded USB Serial NDJSON v1
YoloUNO #1: bridge-node-01 (infrastructure, no synthetic child telemetry)
    <-> same-channel unicast ESP-NOW / command ACK
YoloUNO #2: classroom-node-01 (sensors + LED/RGB + optional safe fan)
```

`identity.py` owns stable IDs and legacy local input aliases. `core.py` retains the
SmartRoom interface and RLock, but tracks one device with `type=combined`.
`command_service.py` retains ACK/state matching, retries and persisted terminal results.
`event_engine.py`, `storage.py` and all Flask routes remain unchanged. Only the UI's
identity, combined controls, capability/provenance and freshness display were adapted.
See TWO_NODE_INTEGRATION_CONTRACT.md for the additive state contract and old histories.

Simulator models the bridge as transport infrastructure and exactly one combined node.
A bridge outage stops forwarding; the node becomes offline after the normal timeout.
Neither a bridge child nor separate sensor/actuator children are fabricated.

Firmware targets: `bridge` and `classroom_node`. Both include shared MAC/payload/queue
rules. Sensor sampling schedules an I2C conversion then polls after 16 ms, allowing
command handling and radio polling between phases. I2C transaction timeout is 10 ms;
this is cooperative bounded polling, not a hard real-time guarantee. Outputs are off
at boot; verified ordinary LED or WS2812 RGB backend is optional. RGB uses the pinned
ESP32 core driver; no assumed pin or installed external sensor library is needed.

Each role is now an independent PlatformIO project with the Arduino framework.
src/main.cpp includes its canonical .ino without changing runtime logic. A shared
PlatformIO config pins dependencies and the official sample's yolo_uno board/variant;
no Arduino IDE or source staging is required. See PLATFORMIO_BUILD.md.

Heartbeat reports `cap` (currently available functions) and `demo` (which are simulated).
Telemetry, ACK and state share the same physical identity. Node-level `simulated`
is conservative and constant for a firmware configuration; per-function metadata
allows real LED + demo sensor on the same node without unsafe demo automation.
Full actuator state follows each new command; ACK includes only the requested field
to remain below 250 bytes. Optional sensor failure removes availability without
inventing readings. Last values remain in history with independent freshness times.

Flask accepts commands (202), maintenance retries/times out every 250 ms, and only a
matching node ACK establishes success. AUTO uses the same node's temperature and
fan, falling back to LED when no fan is available. No sensor means no AUTO actions.
The Gateway policy stops if the laptop stops; node retains the last output state.

MQTT callbacks dispatch RPC quickly. A bounded publishing worker waits for PUBACK,
registers one child and synchronizes attributes/telemetry. Simulation names have SIM-
prefix. Reconnect registers the latest online child; offline history is kept locally
without complete replay. Thresholds are local; cloud rules must be configured separately.

Uptime is MCU monotonic time, not Unix time. Gateway adds receive UTC timestamps;
offline/command deadlines use monotonic time. Restart interrupts pending commands,
preserves database/history/settings, and waits for fresh radio messages. Volatile
firmware cache holds 32 IDs; set operations are idempotent. Run one Gateway process.
