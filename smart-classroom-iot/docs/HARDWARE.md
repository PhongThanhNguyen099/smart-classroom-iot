# Hardware inventory - current two-board model

The project needs exactly two available YoloUNO ESP32-S3 boards: one bridge and one
combined Classroom Node. No relay board is available or required, and no extra
hardware will be purchased. Optional lab modules may be used only after physical
availability, voltage, interface and pin mapping are confirmed.

| Board | Source target | Role |
|---|---|---|
| YoloUNO #1 | firmware/bridge | USB Serial - ESP-NOW infrastructure |
| YoloUNO #2 | firmware/classroom_node | Sensor/heartbeat + onboard LED/RGB + commands/ACK |

Use the verified onboard LED as actuator fallback; firmware pins stay disabled until
checked. Firmware defaults demonstrate both functions in labeled simulation.
Current wiring/build/MAC steps are in [HARDWARE_SETUP.md](HARDWARE_SETUP.md), and pin
confirmation is in [PIN_MAPPING.md](PIN_MAPPING.md). No 220 V or high-current GPIO loads.
