# Hardware setup - exactly two YoloUNO boards

Use only YoloUNO #1 (USB bridge) and YoloUNO #2 (combined Classroom Node). No relay board
is available or required. No hardware purchase. Optional sensors/accessories are used
only when physically available, compatible and verified. Onboard LED is the actuator
fallback after checking the exact board revision, pin mapping, LED type and driver.

## Toolchain and build

Use PlatformIO with the Arduino framework, not Arduino IDE/CLI. Both projects use the
unmodified OhStem sample's yolo_uno board definition and pin variant, with source
commit/checksums in firmware/board_sources.json. Arduino core **3.0.7** and ArduinoJson
**7.2.1** are downloaded automatically by the pinned build configuration. Firmware
retains its core-version guard because ESP-NOW callback signatures can differ.
See [PLATFORMIO_BUILD.md](PLATFORMIO_BUILD.md) for provenance, independent project
commands, install options and troubleshooting; TEST_RESULTS.md records actual builds.

```powershell
py -m venv .venv-firmware
.venv-firmware/Scripts/python.exe -m pip install -r requirements-firmware.txt
$pio = (Resolve-Path .venv-firmware/Scripts/pio.exe).Path
./scripts/build_firmware.ps1
& $pio device list
```

Build individually with `pio run -d firmware/bridge -e bridge` or
`pio run -d firmware/classroom_node -e classroom_node`. No staging is needed.
The vendor profile specifies 8 MB flash; confirm exact board revision, flash/PSRAM
and USB enumeration before flashing. Application pins remain disabled independently
of the vendor variant definitions. No physical board/module is inferred from a build.

## Discover MACs, configure peers, flash

1. With I/O pins disabled and all MAC arrays zero, compile/flash bridge to board #1
   and classroom_node to board #2. Each prints `# STA MAC ...; channel ...` at 115200.
   Zero peers intentionally prevent sending. Record both STA MACs, role/revision in
   config/device_inventory.csv. Identify COM ports one board at a time.
2. Copy firmware/common/config.local.example.h to ignored config.local.h beside it.
   Set BRIDGE_MAC_BYTES and CLASSROOM_MAC_BYTES from those logs and one shared
   CLASSROOM_CHANNEL (1 by default). Rebuild and flash both boards.
3. Example upload commands (replace COM ports with actual values):

```powershell
& $pio run -d firmware/bridge -e bridge -t upload --upload-port COM3
& $pio run -d firmware/classroom_node -e classroom_node -t upload --upload-port COM4
& $pio device monitor -d firmware/bridge -e bridge --port COM3 --baud 115200
& $pio device monitor -d firmware/classroom_node -e classroom_node --port COM4 --baud 115200
```

## LED and sensors

- Start SENSOR_DEMO=1 and ACTUATOR_DEMO=1 for radio/software checks: no physical
  outputs are driven, even if pin numbers have been entered. Both are visibly demo.
- Verify onboard LED with the exact manufacturer schematic and safe blink example.
  Ordinary LED: LED_PIN_VERIFIED=1, LED_PIN=<confirmed GPIO>, correct LED_ACTIVE_LEVEL.
  Addressable RGB: RGB_LED_VERIFIED=1, RGB_LED_PIN=<confirmed GPIO>, LED_PIN_VERIFIED=0.
  Choose one backend. Then set ACTUATOR_DEMO=0. Unconfigured fan/RGB commands reject.
- RGB supports a single verified WS2812-compatible onboard pixel using rgbLedWrite
  from core 3.0.7. setLed toggles it; setRgb changes color. Color order/device variant
  must match the actual pixel; verify visibly before claiming hardware support.
- Set SENSOR_DEMO=0 for physical data or no-sensor operation. USE_SHT31=0, LIGHT_PIN=-1,
  MOTION_PIN=-1 compile without any optional modules and send heartbeat + actuator state.
  With a confirmed SHT31, enable USE_SHT31 and verified I2C pins/address; driver checks CRC.
  DHT20 is also supported at 0x38 with USE_DHT20=1 and USE_SHT31=0. For a one-board
  USB sensor check, use [SENSOR_BENCH.md](SENSOR_BENCH.md); turn SENSOR_BENCH_MODE off
  before expecting ESP-NOW data at the Bridge.
  Light is raw ADC, motion is active-high digital; verify voltage before enabling either.
- HEARTBEAT_INTERVAL_MS and SENSOR_INTERVAL_MS configure firmware periods (>=100 ms).
  Keep Gateway OFFLINE_TIMEOUT_S greater than the actual heartbeat period plus margin.
  SENSOR_DEMO is independent from ACTUATOR_DEMO: real LED + demo environment is mixed,
  not proof of real sensing. Gateway blocks demo temperature from driving a real output.
- FAN_DRIVER_VERIFIED stays 0 without an available safe low-voltage driver/supply.
  No motor/high-current load directly on GPIO; no 220 V or relay requirement.

## Bench and Gateway evidence

Close Serial Monitor on the bridge. Set SIMULATION_MODE=false, SERIAL_PORT=COMx,
SERIAL_BAUDRATE=115200, DATABASE_PATH=data/hardware.sqlite3. Run the README command.
Check `/api/state` has only classroom-node-01, capabilities match actual functions,
seq advances, heartbeat survives missing sensor, and simulated/demo_fields are accurate.
Select MANUAL and send setLed=true/false; correlate command ID, ACK, state, visible LED
and SQLite command history. Repeat the ID to verify cached ACK; unplug node for
>OFFLINE_TIMEOUT_S, reconnect and capture events. Unplug bridge and verify timeout/recovery.
Measure latency/loss only from actual logs, recording resets/channel/distance/duration.
Then follow COREIOT_SETUP.md for remote LED RPC and child synchronization evidence.

Sources: [OhStem onboard LED overview](https://wiki.ohstem.vn/yolo_uno/yolo_uno_khoi_lenh/gioi_thieu_yolo_uno),
[ESP32 core driver](https://github.com/espressif/arduino-esp32/blob/3.0.7/cores/esp32/esp32-hal-rgb-led.h),
[PlatformIO CLI](https://docs.platformio.org/en/latest/core/userguide/index.html).
Manufacturer documentation confirms LED types, but no actual board pin has been verified here.
