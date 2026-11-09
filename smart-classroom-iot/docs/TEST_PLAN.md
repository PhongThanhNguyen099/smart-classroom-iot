# Test plan and hardware evidence

## Automated software

Run `python -m pytest -q` using the venv, then `python scripts/smoke_demo.py` and
`node --check web/static/app.js`. Tests use temporary SQLite DBs, an injected
monotonic clock and fake MQTT client. No secrets, boards or remote tenant required.

Cover protocol limits/nonfinite/typing, heartbeat/state, offline/reconnect,
threshold hysteresis/repeated conditions, acknowledgement/resolution, migration,
settings persistence, command acceptance/ACK/mismatch/rejection/timeout/retry,
restart interruption, simulator duplicate IDs, HTTP endpoints, safe settings,
future database version rejection and simulation/physical automation separation,
cross-origin writes, MQTT child PUBACK gate/attributes/telemetry/reconnect/RPC
duplicate/echo/timeout and malformed Serial. Additional fault tests cover Serial
reconnect/framing and network/queue failure. See the executed results separately.

Firmware: `py scripts/prepare_firmware.py`, then `./scripts/build_firmware.ps1` on
a machine with the documented core/library. All three targets must compile before
flashing. Generic compilation does not verify physical pinout or sensor compatibility.

Portable firmware rules are isolated in `firmware/common/ProtocolRules.h`. With a
host C++ compiler: `g++ -std=c++11 firmware/tests/protocol_rules_test.cpp -o build/protocol_test`,
then run the executable (Windows: `build/protocol_test.exe`). No host C++ compiler
was available in this execution, so this native test is supplied but not reported passed.

## Physical integration matrix — record actual observations

| Test | Procedure | Pass condition | Evidence to collect |
|---|---|---|---|
| MAC/channel | Read boot logs, update local config, stage/rebuild | Roles match borrowed boards, same channel | Inventory + boot log |
| Wireless | Run sensor→bridge for a documented duration | Valid sequence/telemetry at USB | Raw NDJSON and duration |
| Real sensor | Verify module model/voltage, compare reference | Real reading + simulated=false | Pinout photo, reference, samples |
| Local command | Web→Serial→radio→actuator→ACK | ID matches and safe output changes | Node/bridge/Gateway logs + video |
| Lost ACK | Stop actuator / test drop path | Same ID retries, terminal timeout | Attempts and event record |
| Dedup | Repeat same command ID | No extra operation, original ACK | Node state/log |
| Offline | Disconnect sensor for >timeout | One offline event; reconnect clears | SQLite rows and times |
| Cloud children | Connect actual tenant | Separate Room-A/Room-B entities | Redacted device list/relationships |
| Remote command | CoreIOT RPC setLed | Correct real node output + ACK response | Video + ID-correlated log |
| RuleChain | Hot/cool + offline scenarios | Correct server alarms and clear | Debug trace / exported chain |
| Notifications | Trigger new alarm | Real recipient receives | Message + alarm timestamp |
| Reconnect | Restart Serial/broker/Gateway | State resumes, child re-registration | Before/after logs |

Measurement template: record board model/MAC role, core/library version, git/source
version, transport/provenance, trial count, duration, channel, distance and obstacles.
Sequence gaps estimate loss only within a boot/session; record retransmissions and
exclude resets/wraps. Gateway monotonic submit→ACK duration is application round-trip,
not pure radio latency. Use actual samples to calculate min/median/p95 and packet loss;
no numbers are supplied until measured. Keep source logs for every reported statistic.

## Manual browser QA

Desktop/mobile: no horizontal page overflow; readable tables scroll locally; nav works;
initial/empty/offline/error states; canvas does not grow after polling; no console
errors; command changes pending→success only with ACK; filters and event snapshot;
settings survive restart; demo faults recover. Browser inspection in this execution
was blocked by the automation tool's URL detection, so this checklist remains open.
