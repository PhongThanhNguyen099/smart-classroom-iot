# Technology mapping and prioritized remaining work

Implementation is not a grade. No physical or tenant success evidence was available.

| Criterion | Implementation | Evidence | Status |
|---|---|---|---|
| T06 (1.5) | Three ESP-NOW sketches, unicast MAC config, queues/retry/heartbeat | Sources and protocol; compile/radio logs required | Implemented source; compile + hardware unverified |
| T08 (1.0) | Serial aggregator, device manager, MQTT, ACK command service | Automated protocol/command/MQTT mocks, smoke demo | Software tested; physical/cloud end-to-end pending |
| T10 (1.0) | Flask overview/control/history/settings | API tests and HTTP smoke; browser QA checklist | Software implemented/tested; visual + physical demo pending |
| T11 (1.0) | Cloud child telemetry/attributes and two-way RPC, setup guide | Needs actual profile/template/dashboard export/screenshots | Tenant configuration pending |
| T12 (1.0) | RuleChain procedure A/B/C, hysteresis and alarm transitions | Needs actual server trace + export | Manual tenant setup/verification pending |
| T13 (0.5) | Cloud alert telemetry + real channel configuration procedure | Needs provider log and recipient delivery screenshot | Delivery unverified; no credit claimed |
| T15 (2.0) | Gateway API connect/PUBACK/telemetry/attributes/disconnect/reconnect | Mock tests; needs distinct real CoreIOT children + bidirectional demo | Software tested; live integration unverified |
| N06 (optional) | 7 event groups, SQLite lifecycle/snapshots/filter/ACK/history | Automated event/persistence/API tests | Software tested; browser/course acceptance pending |

Priorities for the team:
1. **T15/T08**: obtain course endpoint + Gateway token locally, verify API support and
   two separate child entities, then RPC/ACK and broker reconnect.
2. **T06**: install documented toolchain, compile all targets, borrow boards, record
   MACs/channel, verify safe mapping and radio communication. Real environmental
   module is conditional on lab availability; never buy hardware to satisfy the demo.
3. **T11/T12/T13**: configure tenant dashboard/profile, RuleChain and available real
   notification channel; capture actual server trace and delivery.
4. **T10/N06/report**: manual desktop/mobile browser QA, actual demo video, measured
   latency/loss, final six-section course report and per-student source history.
5. Optional T07 only after core evidence. Relay board extension remains excluded.

No 8/8 or 2/2 completion is asserted. Software readiness and external gates are
recorded in TEST_RESULTS.md; the course template/bonus interpretation needs lecturer confirmation.
