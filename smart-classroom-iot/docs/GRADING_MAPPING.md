# Technology mapping - two boards, no grading claims

Implementation is not a grade. User logs now demonstrate DHT20, analog light and PIR
on Classroom. Hardware radio/LED and live tenant evidence are still pending. Exactly
two boards are used for the implemented bridge<->classroom
architecture; sensor and actuator functions belong to one physical child device.

| Criterion | Current implementation | Evidence / readiness |
|---|---|---|
| T06 (1.5) | Two PlatformIO projects, unicast peers, queues, seq/retry/heartbeat/ACK/cache | Both firmware builds pass with vendor board/variant; real two-board radio tests pending |
| T08 (1.0) | Bidirectional Serial, combined manager, commands/ACK/retry, MQTT RPC | Automated mocks and simulator; real USB/radio/LED end-to-end pending |
| T10 (1.0) | Existing Flask dashboard/API with combined controls and availability | HTTP/API tests; browser visual/manual hardware QA pending |
| T11 (1.0) | Combined-child telemetry/attributes and setup instructions | Actual profile/dashboard/tenant configuration and export pending |
| T12 (1.0) | Local event/AUTO logic plus server RuleChain procedure | Actual server chain, debug trace and alarm lifecycle pending |
| T13 (0.5) | Channel/recipient setup procedure | No real notification delivery evidence; unverified |
| T15 (2.0) | One child Gateway API, connect/PUBACK/attributes/telemetry/disconnect/reconnect/RPC | MQTT serialization/ACK mocks tested; live CoreIOT sync pending |
| N06 (optional) | Existing SQLite/event engine, high temp/offline/reconnect/timeout/failure/history/filter/ACK | Automated persistence/event/API tests; course acceptance and browser QA pending |

Priority: confirm the vendor profile against the actual YoloUNO revision, LED mapping
and both MACs; upload the compiled firmware; demonstrate real radio, LED ACK and faults.
Then configure actual CoreIOT Gateway + one child, remote LED RPC, dashboard, RuleChain
and notification channel. Collect real latency/loss and exports/video before making
completion/score claims. Optional sensors only if physically available; no relay or
new hardware purchase. Real LED plus heartbeat is the fallback when no sensor exists.

Course self-assessment/report must distinguish software simulation from real evidence.
Use TEST_PLAN.md, TEST_RESULTS.md, DEMO_SCRIPT.md and the integration contract. T07 and
bonus interpretation remain subject to lecturer acceptance; no 8/8 or 2/2 is asserted.
