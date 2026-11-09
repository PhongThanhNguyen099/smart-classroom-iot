# CoreIOT setup — manual tenant validation required

No endpoint, Gateway token, tenant version or notification access was supplied.
The implementation follows the official ThingsBoard API; actual CoreIOT compatibility
must be checked on the course server. These are instructions, not successful results.

1. Record CoreIOT URL/version/edition, tenant permissions, MQTT endpoint, supported
   port, TLS CA requirements, Gateway feature and notification channels. Do not put
   credentials or recipient details in screenshots/source control.
2. In Devices, add `Smart-Classroom-Gateway`. Enable **Is gateway**. Leave device
   overwrite options unchanged unless tenant setup requires them. Copy access token
   locally into `.env`. Confirm this is the Gateway credential, not a child token.
3. Set MQTT_HOST, MQTT_PORT, MQTT_TLS_ENABLED, MQTT_GATEWAY_TOKEN and MQTT_ENABLED=true.
   TLS with verified certificates is default (8883). If the course explicitly provides
   a plaintext lab broker, use its specified port/TLS settings only on the trusted lab
   network. Do not disable certificate validation to work around trust errors.
4. First use simulation only with explicit `MQTT_ALLOW_SIMULATION=true`. Start Gateway.
   Look for MQTT connected in `/api/status`. Cloud child names are `SIM-Room-A` and
   `SIM-Room-B`, distinct from physical runs. In Devices, confirm two separate child
   entities and their Gateway relationship. This is the first T15 evidence gate.
5. Open each child's Latest Telemetry. Verify timestamps, `simulated=true`, `online`,
   environmental fields only on Room-A, led/fan/mode on Room-B. Attributes include
   role, transport, protocolVersion and simulated. Capture names and separate series.
6. Create/confirm Device Profile `SmartClassroomNode`. If CoreIOT calls it a template,
   use the equivalent UI for the installed version. Set default RuleChain from
   [RULECHAIN_SETUP.md](RULECHAIN_SETUP.md) after checking tenant permissions.
7. Create dashboard `Smart Classroom`. Add entity aliases for each child (not both
   assigned to Gateway). Add latest-value cards (temperature °C, humidity %, online,
   led/fan/mode), timeseries (temperature/humidity), alarms table and RPC controls.
   For demo, show a prominent SIMULATED label. Use entity-specific data keys.
8. Configure control widget target alias to Room-B. RPC methods `setLed`, `setFan`:
   JSON boolean, or `{"value":true}`. Mode RPC `setMode` params `"AUTO"` / `"MANUAL"`
   or `{"value":"AUTO"}`. Two-way RPC timeout should exceed
   `(COMMAND_RETRIES+1)*COMMAND_TIMEOUT_S + network margin`; use 15–20 s for defaults.
   Gateway response success is issued only after matching ACK.
9. Use the two-way RPC debug/test widget or server UI to send setLed=true. Verify
   command ID locally, ACK success, updated cloud state and response. Switch a node
   offline / drop ACK to verify false + timeout instead of optimistic success.
10. Configure RuleChain and notification recipient/channel. Trigger and capture real
    delivery as described in the RuleChain guide. An alarm card alone does not prove T13.
11. Repeat with SIMULATION_MODE=false, new `data/hardware.sqlite3`, real MAC/pin mapping
    and SENSOR_DEMO=0. Confirm Room-A / Room-B appear separately without SIM prefix;
    inspect per-node simulated field (logical/mixed outputs remain demo).
12. Restart Gateway/network and verify child re-registration, telemetry and control.
    Collect test records, exports with secrets redacted, and recipient delivery proof.

## Troubleshooting

| Symptom | Checks |
|---|---|
| MQTT failed | Exact broker host (no https:// prefix), TLS/port/token, tenant Gateway flag |
| Certificate error | Correct system time, trusted CA chain, broker hostname; keep verification |
| No children | Gateway API supported, correct token, PUBACK errors, child creation permissions |
| Wrong profile | `SmartClassroomNode` exists; confirm type mapping on installed version |
| RPC times out | Child connected, correct alias/SIM prefix, params bool, node online, ACK path |
| Local works, cloud stale | `/api/status` MQTT state and dropped counter, queue/broker permissions |
| No notifications | Tenant SMTP/channel config, recipient, notification rule enabled, actual delivery log |

The cloud publisher has a bounded queue and drops jobs while disconnected; SQLite
retains local history. Reconnect publishes the latest online states, not the complete
offline history. QoS 1 PUBACK is a transport acknowledgement, not grading evidence.

References: [Gateway overview](https://thingsboard.io/docs/reference/gateway-api/overview/),
[telemetry](https://thingsboard.io/docs/reference/gateway-api/telemetry/),
[RPC](https://thingsboard.io/docs/reference/gateway-api/rpc/).
