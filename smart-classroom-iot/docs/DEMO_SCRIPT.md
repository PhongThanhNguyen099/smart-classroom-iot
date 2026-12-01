# Two-board demo (5-10 minutes)

Prepare: clean demo DB, tests passed, two firmware builds only when toolchain exists;
sanitized .env. Label SIMULATION versus REAL HARDWARE. Never show tokens.

1. 0:00-1:00: show exactly two YoloUNO boards, bridge + combined Classroom Node,
   laptop Gateway, no relay/purchase. Launch scripts/run_demo.ps1 for software demo.
2. 1:00-2:00: show one combined node and Bridge transport status; environmental values,
   LED/RGB state, per-function demo/availability and SQLite charts.
3. 2:00-3:00: choose MANUAL, toggle LED, show pending command ID-ACK success; optional
   RGB color. AUTO uses same-node temperature, fan if available or LED otherwise.
4. 3:00-4:00: lower temperature threshold, filter temperature_high and inspect snapshot.
   Sustained heat yields one active condition. Acknowledge read, then clear by cooling
   or threshold change. Explain that cloud thresholds are configured separately.
5. 4:00-5:00: disconnect classroom-node-01 in Settings, wait timeout; show one offline
   event and reconnect resolving it. Repeat with bridge-node-01 transport outage.
   Drop ACK, send LED command, wait retry timeout; show unconfirmed result even if
   logical state changed. Restore ACK and demonstrate a new command succeeding.
6. 5:00-7:00, only with configured tenant: show **one** child SIM-classroom-node-01,
   telemetry + outputs under the same entity, two-way RPC and ID-correlated reply.
   Show real RuleChain debug/export and recipient delivery when available.
7. 7:00-9:00, only with boards: show bridge<->classroom radio, verified onboard LED and
   actual ACK; real sensor only if present. Repeat offline/reconnect. No assumption
   that GPIO ACK proves external load feedback or that demo values are measurements.
8. Finish with grading/readiness table, actual measured evidence and remaining gates;
   report the three students' contributions and AI disclosure accurately.
