# Demo script (5–10 minutes)

Prepare: fresh demo database, install dependencies, tests passed, three role builds
if boards available, sanitized `.env`, CoreIOT tab/recipient inbox ready when configured.
Never show the token. Label every segment SIMULATION or REAL HARDWARE.

1. **0:00–1:00** Explain three borrowed boards + laptop, zero purchase, safe loads.
   Show architecture and mode banner. Launch `./scripts/run_demo.ps1` for software demo.
2. **1:00–2:00** Show two nodes, live readings, last-seen and provenance, then Monitoring
   with stored charts. Explain raw light unit and unknown real sensor availability.
3. **2:00–3:00** Devices → Room-B MANUAL, LED on/off. Show command pending, ID, node ACK,
   success. Select AUTO and let temperature exceed threshold to run simulated fan.
4. **3:00–4:00** Settings → threshold below current temperature; Events → filter
   temperature_high and inspect snapshot; repeated hot samples create one active event.
   Acknowledge reading, then raise threshold to clear. Explain persisted SQLite records.
5. **4:00–5:00** Settings → disconnect Room-A; wait OFFLINE_TIMEOUT_S plus one poll.
   Show single offline event, reconnect and resolved event. Enable drop ACK, send LED
   command, wait `(retries+1)*timeout` plus one poll. Show timeout despite software state
   possibly changing. Re-enable ACK; submit a new command and show recovery.
6. **5:00–7:00, only if configured** Show distinct cloud child devices and telemetry,
   send two-way RPC, correlate local command/ACK/response. SIM- names prove software
   integration only. Show actual RuleChain trace and real recipient delivery for T13.
7. **7:00–9:00, only with boards** Repeat Serial/ESP-NOW→CoreIOT→RPC→actuator→ACK with
   physical output and verified sensor, capture logs/video. Avoid claiming logical
   fan state proves a physical fan. Show offline/reconnect on unplug/replug.
8. **Final** Present grading table, measured results (only if captured) and unresolved
   hardware/cloud gates. Record three students' contributions and AI disclosure.

On failure: use test plan and troubleshooting, mark criterion unverified. Do not
replace missing hardware/cloud evidence with undisclosed sample data.
