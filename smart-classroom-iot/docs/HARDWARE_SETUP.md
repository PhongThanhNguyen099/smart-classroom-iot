# Hardware setup / Windows build

Only the lab announcement confirms 5 YoloUNO and 2 relay boards; sensors, GPIOs,
USB details and relay electrical interfaces are not confirmed. Borrow three boards
at 301B9/812H6, return at day's end. No purchase or mains-voltage dependency.

| Allocation | Role | Confirm before use |
|---|---|---|
| YoloUNO #1 | USB bridge | Exact ESP32-S3 model, USB mode, driver/COM, MAC |
| YoloUNO #2 | Room-A sensor | Actual module model, voltage, driver, pinout |
| YoloUNO #3 | Room-B actuator | Safe LED GPIO or driver and low-voltage load |
| Relay board | Optional, not implemented | Model, interface, supply, active level; never mains |

## Reproducible target

The source targets **Espressif Arduino ESP32 core 3.0.7** and **ArduinoJson 7.2.1**.
It deliberately rejects other core versions because callback signatures change.
Generic compile target: ESP32S3 Dev Module, `esp32:esp32:esp32s3`, USB hardware CDC
enabled. This is a compilation profile, NOT evidence of an exact YoloUNO board mapping.
Verify flash/PSRAM/USB settings with the board revision before flashing. Pin defaults
are all disabled, no built-in LED mapping is assumed.

Install Arduino CLI from its official release, then in PowerShell:
```powershell
arduino-cli core update-index --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core install esp32:esp32@3.0.7 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli lib install ArduinoJson@7.2.1
py scripts/prepare_firmware.py
./scripts/build_firmware.ps1
arduino-cli board list
arduino-cli upload -p COM3 --fqbn esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc build/arduino/bridge
```

Change COM port for each board and upload sensor_node / actuator_node respectively.
For Arduino IDE: install the same core/library versions, run staging, open
`build/arduino/<role>/<role>.ino`, select the verified board options, compile/upload.
Edit canonical files in `firmware/`, rerun staging after every change. Shared headers
are staged beside each sketch because Arduino builds sketches in a temporary folder.

## MAC and safe I/O setup

1. First flash safe defaults to print `# STA MAC ...` on each board at 115200 baud.
   MACs all zero intentionally disable transmission. Record results in inventory.
2. Copy `firmware/common/config.local.example.h` to `config.local.h` in the same folder.
   Set all three STA MAC arrays and one common channel (default 1). Rebuild/upload
   all roles; changing borrowed boards requires updating this file, not application IDs.
3. Leave SENSOR_DEMO=1 to test radio using **labeled fake** measurements.
4. Check [PIN_MAPPING.md](PIN_MAPPING.md), enable only confirmed modules and set
   SENSOR_DEMO=0 for measurements. ADC light is raw counts; digital motion assumes
   a verified compatible active-high output. Optional SHT31 code uses I2C with CRC;
   if another sensor is borrowed, implement its driver behind `readSensors`.
5. No fan/motor/relay driven directly from GPIO. Use lab-approved low-voltage driver
   or LED. Disabled outputs remain software state; partially disabled actuator is
   conservatively labeled simulated. No physical load feedback is available.
6. Close Serial Monitor, set SIMULATION_MODE=false and SERIAL_PORT=COMx in `.env`.
   A port set to auto is selected only with exactly one recognized USB candidate.

Radio reconnect uses repeated peer registration and MAC send retries. Reboot a failed
initialization; matching channel/MAC must be corrected manually. Disconnecting a node
generates offline after 15 seconds in bridge diagnostics and configured timeout in Python.
Known limits: lab unencrypted unicast; no secure provisioning, durable command cache,
watchdog recovery policy, or physical feedback. Do not claim actuator ACK measures load.

Sources: [ESP32 core 3.0.7](https://github.com/espressif/arduino-esp32/tree/3.0.7),
[Arduino CLI](https://arduino.github.io/arduino-cli/),
[SHT3x manufacturer datasheet](https://sensirion.com/media/documents/213E6A3B/63A5A569/Datasheet_SHT3x_DIS.pdf).
