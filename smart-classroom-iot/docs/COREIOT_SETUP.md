# CoreIOT - one combined child, manual tenant validation required

No endpoint, token, tenant version or notification channel was supplied. Software is
checked with MQTT mocks; no live synchronization, RuleChain or delivery is claimed.
The Gateway entity and its child have distinct meanings: one laptop Gateway plus one
physical classroom child, behind a bridge that is infrastructure (not a second child).

1. Record actual tenant URL/version/edition, Gateway API availability, MQTT host/port,
   TLS CA and permissions. Add Smart-Classroom-Gateway with Is gateway enabled; copy
   its token locally into .env, never into source/screenshots.
2. Existing configuration keys are unchanged: MQTT_ENABLED, MQTT_HOST, MQTT_PORT,
   MQTT_TLS_ENABLED, MQTT_GATEWAY_TOKEN, MQTT_CLIENT_ID. TLS certificate verification
   is enabled by default. Only use a plaintext lab endpoint if the course specifies it.
3. Laptop simulation requires SIMULATION_MODE=true and MQTT_ALLOW_SIMULATION=true.
   Run Gateway; verify `/api/status` mqtt=connected. Exactly one child named
   **SIM-classroom-node-01** should register via v1/gateway/connect, type SmartClassroomNode.
   No SIM-Room-A, SIM-Room-B or bridge-node-01 children should be newly created.
4. In this child's Latest Telemetry verify environmental values and led/fan/mode/rgb
   share one entity, with correct receive timestamps, online, simulated and demoFields.
   Attributes include role=combined, transport, protocolVersion=1, capabilities and
   demoFields. Capabilities update after unavailable sensors/outputs change. Demo flags
   distinguish sensor demo from real outputs on a mixed node.
5. Create/confirm SmartClassroomNode Device Profile (or template equivalent). Add one
   dashboard alias for this child, not separate sensor/actuator aliases or the Gateway.
   Add temperature/humidity/time-series/online, LED/mode, alarms and supported controls.
   Show demo labels and capabilities; hide physical fan control if no safe driver exists.
6. Target the **same child alias** for two-way RPC: setLed params true/false or
   {"value":true}; setMode params "MANUAL"/"AUTO" or {"value":"MANUAL"}.
   Optional setRgb params [16,0,0] or {"value":[16,0,0]}. setFan is available only when
   advertised (demo or verified driver). Use timeout 15-20 s with default retry settings.
7. Send setMode=MANUAL, then setLed=true/false. Correlate local command ID, pending->ACK
   success, cloud RPC result.success and updated state. A 202 local response only means
   acceptance. Drop ACK in simulation to verify result.status=timeout, success=false.
8. Configure same-child alarm RuleChain and available notification channel using
   RULECHAIN_SETUP.md. Capture actual debug trace, exported dashboard/chain and recipient
   delivery; local SQLite events and mocks do not prove server execution or T13.
9. Repeat with two real boards, SIMULATION_MODE=false and a fresh hardware DB. The
   child is **classroom-node-01** (no SIM prefix). Set SENSOR_DEMO=0 for real sensing or
   no-sensor operation and ACTUATOR_DEMO=0 after verifying onboard LED. Per-function
   metadata must match actual hardware. No available sensor means no real environmental
   measurement claim; still test real radio, heartbeat, LED and ACK.
10. Verify unplug/replug node, USB reconnect, broker restart and Gateway restart.
    Confirm offline alarm, recovery, one child re-registration and renewed LED RPC.
    Record board inventory, logs, visible LED video and matching UTC IDs/timestamps.

Existing Room-A/Room-B cloud dashboard aliases must be changed; the Gateway does not
delete old tenant entities or rewrite their history. No fake independent sensor and
actuator children are created. See TWO_NODE_INTEGRATION_CONTRACT.md.

| Symptom | Check |
|---|---|
| No child | Gateway token/flag, server Gateway API support, connect PUBACK, creation permission |
| MQTT/TLS failure | Exact host/port, CA chain/time, Gateway token (not child token) |
| RPC rejected/timed out | New child alias/SIM prefix, capability, MANUAL mode, serial/radio/ACK path |
| Local data current/cloud stale | MQTT state, dropped counter, broker permissions/reconnect |
| Missing notification | Actual channel config, rule recipient, Created transition and delivery log |

Queue is bounded at 500 jobs. Disconnected/overflow jobs increment mqtt_dropped; full
history remains local. Reconnect sends current online state, not complete historical
replay. PUBACK proves broker receipt, not application execution or grading completion.
References: [Gateway API](https://thingsboard.io/docs/reference/gateway-api/overview/),
[telemetry](https://thingsboard.io/docs/reference/gateway-api/telemetry/),
[RPC](https://thingsboard.io/docs/reference/gateway-api/rpc/).
