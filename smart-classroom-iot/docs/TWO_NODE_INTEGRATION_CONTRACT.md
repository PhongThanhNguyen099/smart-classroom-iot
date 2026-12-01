# Two-node integration contract - T10 / N06

## Identity and compatibility

| Before | Now | Compatibility |
|---|---|---|
| Room-A sensor + Room-B actuator | classroom-node-01, type=combined | One physical entity; both functions on the same board |
| Bridge firmware infrastructure | bridge-node-01 infrastructure | Only status metadata; no fake telemetry or MQTT child |
| sensor_node / actuator_node sketches | classroom_node sketch | Reflash both boards; old role sketches are removed |
| SENSOR_MAC_BYTES / ACTUATOR_MAC_BYTES | CLASSROOM_MAC_BYTES | Local firmware config must be updated; BRIDGE_MAC_BYTES stays |
| SIM-Room-A / SIM-Room-B | SIM-classroom-node-01 | Update cloud aliases/widgets; old cloud entities are not deleted by code |

Local `SmartRoom.command`, POST `/api/command`, and simulation offline controls accept
Room-A or Room-B as aliases for the one combined ID. Returned command.device and
radio target always use classroom-node-01. No aliases are emitted from `/api/state`,
radio or cloud. Old radio IDs are rejected to avoid accidentally registering extra boards.
MQTT RPC uses the new child name (including SIM- prefix in laptop simulation).

All Flask URLs, HTTP 202 acceptance semantics, command statuses, settings names,
event/history filters and SQLite schema remain unchanged. Stored Room-A/Room-B
histories are preserved literally, with no destructive migration; query those old IDs
for old records, and the new ID for new records. Do not alias history queries silently.
Use a separate DB for demo and physical runs. GET command-by-ID retains the existing
bounded in-memory lookup; full persisted history is held by SQLite.

## Stable v1 messages

Radio/Serial retain `v`, `device`, `type`, `seq`, `ts` (uptime), `simulated`,
`telemetry`. Downlink retains `target`, `id` (16 lowercase hex digits), `method`,
`value`. Examples in the task were logical, not a new incompatible wire encoding.
See COMMUNICATION_PROTOCOL.md for exact framing, size and examples.

Methods remain setLed(boolean), setFan(boolean), setMode(AUTO/MANUAL); setRgb([r,g,b])
is additive. Disabled physical outputs reject commands; demo outputs require explicit
ACTUATOR_DEMO. Only the requested field is mandatory in ACK telemetry. A subsequent
state message contains all available output fields. Serial delivery is not ACK.

## Additive state fields for the web developer

`/api/state` is still keyed by device ID, now only classroom-node-01. Existing online,
telemetry, last_seen, last_seen_iso, simulated and last_command fields remain.
- `type`: combined (render both sensing and controls).
- `capabilities`: booleans for temperature/humidity/light/motion/led/fan/rgb.
- `demo_fields`: list of simulated functions; node.simulated alone may describe mixed I/O.
- `field_seen`: per-field last receive Unix seconds; heartbeat never refreshes these.
- `stale_fields`: fields older than OFFLINE_TIMEOUT_S; unavailable capabilities must
  also be labeled stale even when the node is still online.

`/api/status` adds classroom_device and bridge={id,infrastructure,online,simulated}.
For Serial, bridge.online means USB open, not proof of radio health; classroom.online
is derived from actual uplinks. Simulation fault controls accept bridge-node-01 as
well as classroom-node-01, keeping Bridge out of `/api/state` and cloud children.

Packet heartbeat adds compact cap/demo bit masks. Missing metadata is tolerated by
the decoder, but unknown outputs are not commandable until advertised. New firmware
sends metadata before measurements. Sensor absence is not device offline. A driver
failure can emit error/code=sensor_unavailable, recorded as device_error.

## N06 compatibility

EventEngine and EventStore implementations are untouched. Existing temperature_high,
humidity_high, device_offline, device_reconnected, command_timeout,
actuator_state_mismatch and runtime_exceeded keep their semantics and filtering.
Command service also records command_failed for rejected/failed ACKs, and core records
device_error. Event IDs/snapshots/acknowledgement APIs do not change. Offline/reconnect
now describes the entire combined node; unplugging a sensor alone does not create a
second device or a node-offline event. Existing condition hysteresis remains unchanged.

The small UI adaptation changes hardcoded IDs/combined role and gates buttons on
capabilities; it does not redesign pages or replace the teammate's T10/N06 modules.
AUTO is Gateway policy: same-node temperature controls fan if available, otherwise LED.
Demo temperature cannot drive any physical chosen output, including mixed nodes.
