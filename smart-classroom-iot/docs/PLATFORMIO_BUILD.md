# PlatformIO firmware build — Windows

Two independent PlatformIO projects use the Arduino framework:

| Project | Default environment | Canonical firmware |
|---|---|---|
| firmware/bridge | bridge | bridge.ino |
| firmware/classroom_node | classroom_node | classroom_node.ino |

Each src/main.cpp explicitly includes the used framework libraries for dependency
discovery, then includes its existing .ino as ordinary C++. No sketch copying,
Arduino IDE, Arduino CLI or generated function prototypes are needed. The shared
common headers and all radio/heartbeat/telemetry/command/ACK logic remain in place.
Python Gateway, CoreIOT integration and N06 require no changes for this build migration.

## Install the tools once

From the smart-classroom-iot directory in PowerShell:

```powershell
py -m venv .venv-firmware
.venv-firmware/Scripts/python.exe -m pip install -r requirements-firmware.txt
$pio = (Resolve-Path .venv-firmware/Scripts/pio.exe).Path
```

Alternatively use the PlatformIO VS Code extension and its terminal, where pio is
already on PATH. Open firmware/bridge or firmware/classroom_node as its own project.
Keep one chosen PlatformIO Core on PATH to avoid version/cache notices from another
installation. The separate tooling venv leaves the Gateway's requirements unchanged.
First build downloads the platform, Espressif framework/toolchain and ArduinoJson;
allow GitHub/PlatformIO package access and writes to the user's .platformio cache.

## Build independently

```powershell
& $pio run -d firmware/bridge -e bridge
& $pio run -d firmware/classroom_node -e classroom_node
```

Or use the helper (does not upload):

```powershell
./scripts/build_firmware.ps1
./scripts/build_firmware.ps1 -Node bridge
./scripts/build_firmware.ps1 -Node classroom_node
```

The helper finds pio on PATH, the local .venv-firmware or the VS Code PlatformIO venv;
use -PioExe '<absolute path to pio.exe>' to select another installation. It propagates
build failures and can be run from any working directory. Build output is isolated
under each project's .pio/build/<environment>/; artifacts and tooling venv are ignored.
The previous prepare_firmware.py remains an optional legacy source-packaging utility;
PlatformIO never invokes it or builds the old build/arduino directories.

## Board support and pinned dependencies

- board=yolo_uno uses **unmodified vendor files** from the repository linked by
  [OhStem's installation guide](https://wiki.ohstem.vn/orc_bot/arduino_platformio/cai_dat).
  The custom board file is firmware/boards/yolo_uno.json, and its actual variant is
  firmware/variants/yolo_uno/pins_arduino.h. Shared boards_dir / variants_dir point
  both projects at those files; no generic ESP32-S3 pin map is substituted.
- Source repository: AITT-VN/orc_hub_arduino_examples, commit
  de3864343c048cdf53f035c10a20d2dd785860d4. firmware/board_sources.json records exact
  immutable URLs, retrieval date and SHA-256 checksums. Preserve attribution and
  review upstream changes before replacing these files.
- The selected vendor profile specifies ESP32-S3, 240 MHz, 8 MB flash, QIO, the vendor
  partitions, and native USB VID/PID. Actual board revision/flash/PSRAM still need
  physical verification. No PSRAM or alternate flash size is guessed or enabled here.
- platformio_common.ini pins pioarduino release **51.03.07**, which supplies Espressif
  Arduino **3.0.7** and its matching IDF libraries. The upstream release's manifest
  labels itself 51.3.6; the framework package is still explicitly 3.0.7. This preserves
  Protocol.h's exact core-version/callback check. The registry platform's Arduino
  version differs, so do not replace the platform with an unpinned espressif32.
- ArduinoJson **7.2.1** is installed via lib_deps. WiFi, ESP-NOW, FreeRTOS, Wire and
  the RGB driver come with the pinned framework. No relay, servo, sensor-driver or
  third-party NeoPixel library is required by the current source.
- The dependency finder uses deep mode without preprocessing SOC guards. Explicit
  library includes in src/main.cpp keep WiFi's Network dependency visible; deep+
  can incorrectly omit that edge in this pinned framework. Do not fetch an unrelated
  registry library to resolve Network.h: it is part of the Espressif Arduino core.
- Both projects define ARDUINO_USB_MODE=1 and ARDUINO_USB_CDC_ON_BOOT=1 as in the
  [OhStem configuration guide](https://wiki.ohstem.vn/orc_bot/arduino_platformio/cau_hinh_project).
  Serial.begin(115200) stays in both firmware roles; monitor_speed is 115200.

## Configure peers, upload, monitor

Keep all application GPIOs disabled for the first flash. Connect one board at a time
and list ports, then upload the matching role (COM numbers below are examples):

```powershell
& $pio device list
& $pio run -d firmware/bridge -e bridge -t upload --upload-port COM3
& $pio run -d firmware/classroom_node -e classroom_node -t upload --upload-port COM4
& $pio device monitor -d firmware/bridge -e bridge --port COM3 --baud 115200
& $pio device monitor -d firmware/classroom_node -e classroom_node --port COM4 --baud 115200
```

Exit monitor with Ctrl+C. If first upload fails, hold BOOT and press RESET as the
manufacturer describes, select the bootloader port and retry. CDC may enumerate a
different COM port after reset/upload. Close monitors before Python Gateway opens
the bridge port; only one program should own it. USB baud is a CDC setting, while the
vendor upload speed is separate and need not equal 115200.

Record both '# STA MAC ...' boot lines. Copy firmware/common/config.local.example.h
to ignored config.local.h beside it, set BRIDGE_MAC_BYTES and CLASSROOM_MAC_BYTES and
one shared channel. Rebuild/upload both projects; zero MACs intentionally disable
transmission. See HARDWARE_SETUP.md for radio/LED/ACK evidence and timeout tests.

Vendor variant symbols are reference mappings, not approval of a physical connection:
PIN_NEOPIXEL is a real GPIO constant in that source, while LED_BUILTIN/RGB_BUILTIN use
the framework's virtual LED encoding. Do not treat them interchangeably or substitute
an arbitrary ESP32 board's LED pin. Existing LED_PIN/RGB_LED_PIN, verification flags
and optional sensor pins remain disabled until the actual board and modules are checked.
Keep ACTUATOR_DEMO=1 for logical output demonstration; no GPIO is driven in this mode.

No relay module, mains load or direct high-current GPIO connection is part of this
project. Upload/USB enumeration, visible LED/RGB behavior, real ESP-NOW delivery and
sensor availability remain bench checks even after successful compilation.

## Checks and troubleshooting

```powershell
& $pio project config -d firmware/bridge --json-output
& $pio project config -d firmware/classroom_node --json-output
& $pio run -d firmware/bridge -e bridge -t clean
```

Unknown board/variant: open the intended role directory; ensure shared boards/ and
variants/ are present and the extra_configs path is intact. Core-version error:
restore the pinned platform instead of removing Protocol.h's guard. Permission or
download failure: provide normal package-cache/network access and retry; do not
disable certificate verification. Compile results and hardware limits are recorded
in TEST_RESULTS.md; a successful build is not an upload or live radio test.
