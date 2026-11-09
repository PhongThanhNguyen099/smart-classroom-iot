# Communication protocol v1

ESP-NOW payload and USB line: UTF-8 compact JSON, at most **250 bytes excluding LF**.
CR is ignored, LF terminates a Serial record. Oversized records are discarded until
the next LF. JSON values must be finite. Diagnostics start with `#` and are rejected
by the Python decoder. Radio source MAC must match the configured node role.

Telemetry example (schema, not a captured measurement):
```json
{"v":1,"device":"Room-A","type":"telemetry","seq":12,"ts":24000,"simulated":true,"telemetry":{"temperature":31.2,"humidity":64,"light":300,"motion":false}}
```

`seq` and `ts` are uint32; timestamp is MCU uptime milliseconds, not Unix time.
IDs match `[A-Za-z0-9_-]{1,32}`. Types: telemetry, state, heartbeat, ack. Explicit
boolean `simulated` is mandatory. Gateway timestamps receipt in UTC. A bounded window
of 32 sequence+uptime tuples drops retransmissions. This is not a cryptographic replay defense.
Heartbeat may omit telemetry; state/telemetry/ack require a nonempty telemetry map.

Allowed values: temperature -40..125 °C, humidity 0..100 %, light 0..1000000
(demo or raw ADC, never assume lux), motion/led/fan booleans, mode AUTO/MANUAL.
No unknown telemetry keys. A hardware driver with no valid readings sends heartbeat
only; missing values are not replaced with samples.

Downlink:
```json
{"v":1,"type":"command","id":"0123456789abcdef","target":"Room-B","method":"setFan","value":true}
```

Methods: setLed/setFan with JSON boolean, setMode with AUTO or MANUAL.
IDs are 16 lowercase hex digits. Gateway permits one in-flight command per actuator.
Serial write and ESP-NOW send status do not establish execution success.

ACK:
```json
{"v":1,"device":"Room-B","type":"ack","seq":9,"ts":18000,"simulated":true,"id":"0123456789abcdef","status":"success","telemetry":{"led":false,"fan":true,"mode":"MANUAL"}}
```

Gateway requires matching target, ID, provenance and requested state for success.
ACK status rejected is terminal; inconsistent success state becomes failed + event.
Late ACK after timeout cannot change the recorded terminal result. Timeout means
execution unconfirmed, including when the node applied a command but all ACKs were lost.
Restart marks pending commands interrupted. Retry defaults: 2 seconds, 2 retries
(3 total sends). Same ID is reused. Firmware stores 32 command results and replays
the original ACK on duplicate, without changing GPIO again. Cache expires by eviction
or reboot. No toggle/increment methods; set operations are idempotent across reboot.

Radio sends use same-channel unicast, up to three MAC-delivery attempts. Command
application ACK and Gateway timeout/retry provide the next layer. Telemetry uses
MAC retries and subsequent periodic samples, without durable radio buffering.
Unencrypted MAC allowlisting is only appropriate to this trusted lab demo; no claim
of production authentication/encryption. Channel mismatch cannot be fixed by retries.

ESP-NOW constraint and callback queue design follow
[Espressif ESP-NOW documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/network/esp_now.html).
