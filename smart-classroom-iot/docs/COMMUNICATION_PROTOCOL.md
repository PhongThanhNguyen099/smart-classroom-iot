# Communication protocol v1 - combined node

ESP-NOW payload and USB line are compact UTF-8 JSON, at most **250 bytes excluding LF**.
CR is ignored, LF terminates a record. Oversized lines are discarded through the next
LF. Diagnostics start with #. Bridge accepts only configured Classroom STA MAC and
`device=classroom-node-01`; commands target this same ID. Bridge has infrastructure ID
bridge-node-01, but emits no invented child-device telemetry.

Every uplink has v=1, device, type, seq:uint32, ts:uint32 uptime milliseconds and
simulated:boolean. The Gateway adds receive UTC timestamps. A 32-entry seq+uptime
window drops duplicate uplinks; it is not cryptographic replay defense.

```json
{"v":1,"device":"classroom-node-01","type":"telemetry","seq":101,"ts":24000,"simulated":true,"telemetry":{"temperature":29.5,"humidity":65}}
```

Types: telemetry, heartbeat, state, ack, error. State/telemetry/ACK require nonempty
telemetry objects; optional telemetry on heartbeat is validated too. Values allowed:
temperature -40..125 deg C, humidity 0..100 %, light 0..1000000 (demo/raw ADC, not calibrated
lux), motion/led/fan booleans, mode AUTO/MANUAL, rgb exactly three integers 0..255.
No unknown fields within telemetry or NaN/Infinity. Sensor and output messages are
separate to fit the radio cap; Gateway merges them under one identity.

```json
{"v":1,"device":"classroom-node-01","type":"heartbeat","seq":102,"ts":24001,"simulated":true,"cap":31,"demo":15}
```

cap/demo are paired integers 0..127. Bits: temperature=1, humidity=2, light=4, motion=8,
led=16, fan=32, rgb=64. cap means currently available; demo is a subset, indicating
which functions are simulated. Example above: demo sensors + physical LED. Capabilities
update on sensor failure; the node still sends heartbeats when no sensor is present.
Node simulated=true conservatively means demo sensor or output mode is configured;
it is stable across driver failure. A physical-only node has simulated=false and demo=0.
No missing measurement is synthesized unless SENSOR_DEMO was explicitly enabled.

```json
{"v":1,"type":"command","id":"0123456789abcdef","target":"classroom-node-01","method":"setLed","value":true}
```

Methods: setLed/setFan boolean, setMode AUTO/MANUAL, setRgb [r,g,b]. IDs are 16 lowercase
hex digits. One command per node may be in flight. Legacy input aliases exist only
at local API entry, never as extra radio/cloud identities.

```json
{"v":1,"device":"classroom-node-01","type":"ack","seq":103,"ts":24002,"simulated":true,"id":"0123456789abcdef","status":"success","telemetry":{"led":true}}
```

ACK carries the requested field and status success/rejected. Gateway correlates ID,
device, provenance and requested value. A mismatch becomes failed, never success.
Node publishes full available actuator state after execution; periodic state also
repairs missed state messages. RGB and LED control the same onboard indicator.
Malformed/unknown commands are dropped; valid commands to unavailable outputs receive
rejected ACK. error uplinks use a bounded code, e.g. sensor_unavailable, for diagnostics.

Retry defaults: Gateway 2 seconds per attempt, 3 total sends, same ID. Firmware caches 32 command result
snapshots and replies to duplicates without applying GPIO again; cache is volatile.
Late ACK after timeout cannot change the terminal result. Timeout means execution
unconfirmed (it may already have happened). Restart marks pending commands interrupted.
Set operations are idempotent; exactly-once delivery across reboot is not claimed.

Radio uses same-channel unicast and up to three MAC-delivery attempts. Wi-Fi callbacks
only copy bounded frames into queues; JSON, sensor reads and output handling run in
loop(). No encryption or secure provisioning is claimed; trusted lab only. Packet size
checks occur before transmit; tests include maximum seq/uptime and RGB ACK sizes.
Reference: [ESP-NOW](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/network/esp_now.html).
