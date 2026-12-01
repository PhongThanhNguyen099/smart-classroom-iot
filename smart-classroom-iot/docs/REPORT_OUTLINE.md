# Report scaffold — adapt to the actual six-section course template

The official template was not provided. The following six sections are a working
outline, not a claim that their titles match the lecturer's required template.

1. **Introduction and problem**: classroom requirements, 3-person team, available
   borrowed hardware, zero-cost constraint, objectives and actual scope.
2. **System analysis and technology mapping**: functional/nonfunctional requirements,
   architecture, data flow, device allocation, protocol/ACK design, grading table.
3. **Implementation**: firmware, configurable drivers/pins, gateway concurrency,
   persistence/events, dashboard, CoreIOT API/RuleChain/notification configuration.
4. **Measurement and verification**: environment and versions, automated results,
   real test matrix, evidence inventory, actual latency/loss data and uncertainty.
   Keep simulation/mock results distinct. Leave hardware figures blank until measured.
5. **Conclusion and future work**: achieved behaviors, limitations, unverified gates,
   source code user guide (README/build/config/demo/troubleshooting), improvements.
6. **Project management and references**: task assignment, technology self-assessment,
   contribution history, AI disclosure and references below (or move to the locations
   required by the official template).

| Member | Planned ownership | Actual contribution / commit evidence |
|---|---|---|
| Student 1 — fill name | ESP-NOW, firmware, inventory and measurements | Pending team entry |
| Student 2 — fill name | Gateway, database, command service, web | Pending team entry |
| Student 3 — fill name | CoreIOT, RuleChain, notifications, integration/report | Pending team entry |

Use GRADING_MAPPING.md for self-assessment; replace statuses only with captured
evidence. Git metadata exists in the parent workspace; use actual per-member commits and
reviewed contributions rather than inferring individual authorship from the starter. AI disclosure: Codex assisted repository review,
implementation, tests and documentation. Team members must review, validate hardware,
verify tenant configuration, and explain the submitted code; record actual human changes.

References (accessed 2026-11-09):
1. [Espressif ESP-NOW](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/network/esp_now.html).
2. [Arduino ESP32 core 3.0.7 source](https://github.com/espressif/arduino-esp32/tree/3.0.7).
3. [ThingsBoard Gateway overview](https://thingsboard.io/docs/reference/gateway-api/overview/).
4. [Gateway telemetry](https://thingsboard.io/docs/reference/gateway-api/telemetry/).
5. [Gateway RPC](https://thingsboard.io/docs/reference/gateway-api/rpc/).
6. [Gateway attributes](https://thingsboard.io/docs/reference/gateway-api/attributes/).
7. [Paho MQTT Python client](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html).
8. [ThingsBoard Create Alarm](https://thingsboard.io/docs/reference/rule-engine/nodes/action/create-alarm/).
9. [ThingsBoard Notification Center](https://thingsboard.io/docs/user-guide/notifications/).
10. [Sensirion SHT3x datasheet](https://sensirion.com/media/documents/213E6A3B/63A5A569/Datasheet_SHT3x_DIS.pdf) — optional driver only, module availability unconfirmed.
