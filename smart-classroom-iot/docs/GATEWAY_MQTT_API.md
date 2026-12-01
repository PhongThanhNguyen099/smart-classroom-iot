# Gateway MQTT API contract - one combined classroom child

Original API review: 2026-11-09; two-node migration: 2026-12-01. This does not
establish the course CoreIOT version; validate the examples against that tenant.
MQTT 3.1.1, access token username, QoS 1, paho callback API v2; TLS verified by default.

| Topic | Direction | Example schema |
|---|---|---|
| v1/gateway/connect | publish | `{"device":"classroom-node-01","type":"SmartClassroomNode"}` |
| v1/gateway/disconnect | publish | `{"device":"classroom-node-01"}` |
| v1/gateway/telemetry | publish | `{"classroom-node-01":[{"ts":1794000000000,"values":{"temperature":30,"simulated":false,"online":true}}]}` |
| v1/gateway/attributes | publish | `{"classroom-node-01":{"role":"combined","simulated":false,"protocolVersion":1,"transport":"esp-now-serial"}}` |
| v1/gateway/rpc | subscribe | `{"device":"classroom-node-01","data":{"id":5,"method":"setFan","params":true}}` |
| v1/gateway/rpc | publish | `{"device":"classroom-node-01","id":5,"data":{"success":true,"status":"success","commandId":"0123456789abcdef","simulated":false}}` |

Examples are illustrative. `ts` on cloud telemetry is Gateway receive Unix milliseconds,
not MCU uptime. Gateway connects each child, waits for PUBACK in a separate publishing
thread, then sends attributes and telemetry. On reconnect the online children are
registered again and current snapshots sent. When Python detects node offline it
sends online=false before child disconnect. The installed server must support these
Gateway topics and child registration semantics.

Server request IDs are echoed unchanged in responses. Incoming params can be a scalar
boolean/mode string or `{value: ...}`. Malformed packets are rejected and logged without
printing secrets. Requests to an unknown/offline/sensor target receive rejected results.
Duplicate RPC IDs within the current bounded session reuse the pending/cached result;
they do not submit another command. Responses delivered back to the same subscription
are ignored. Cache is not durable across Gateway reboot; child command IDs and set
semantics limit unintended repetition, but exactly-once delivery is not claimed.

Execution response statuses: success only from a matching node ACK and requested state;
rejected, failed (state mismatch), timeout (unconfirmed, possibly executed). Dispatch
does not return success. Timeouts originate from Gateway maintenance; MQTT callback
does not wait for Serial or radio loops. No shared attribute subscription or attribute
based automation is claimed; runtime thresholds are local and cloud rules are configured
separately. Cloud replies during outages are best effort; the local command audit persists.

Queue: 500 jobs; overflow/disconnected jobs increment mqtt_dropped. No cloud history
replay. Registration waits 5 seconds for PUBACK; failed registration blocks that job's
telemetry, next job attempts registration again. MQTT reconnect backoff 1–30 seconds.

Sources: [Connection/topics](https://thingsboard.io/docs/reference/gateway-api/overview/),
[telemetry](https://thingsboard.io/docs/reference/gateway-api/telemetry/),
[attributes](https://thingsboard.io/docs/reference/gateway-api/attributes/),
[RPC request/reply](https://thingsboard.io/docs/reference/gateway-api/rpc/),
[Paho client](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html).

## Two-node identity and metadata

Exactly one child, classroom-node-01 (SIM-classroom-node-01 in laptop simulation).
Bridge is infrastructure; no fake sensor/actuator children. Attributes include
role=combined, capabilities and demoFields. The latter two are refreshed when they
change, and included in cloud telemetry. On serial mixed/demo firmware inspect those
fields; the SIM prefix describes laptop simulation, not every possible demo sensor.
setRgb supports [r,g,b] or {value:[r,g,b]}; setLed/setFan/setMode schemas are unchanged.
Local legacy aliases do not create cloud aliases; update old cloud widget targets.
