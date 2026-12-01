# Pin mapping - actual board confirmation required

No GPIO assignment is verified. Defaults remain disabled. Manufacturer documentation
lists an onboard D13 LED and RGB NeoPixel, but this does not establish the borrowed
board revision or mapping from D13 to ESP32 GPIO. Never copy pin numbers from another
ESP32-S3 board or assume an optional sensor is connected.

PlatformIO now imports the unmodified OhStem sample's board/variant from the commit
recorded in firmware/board_sources.json. These are vendor-provided mappings, not an
assertion that the borrowed board revision or an attached module has been tested.
LED_BUILTIN/RGB_BUILTIN in that variant use a virtual LED encoding; PIN_NEOPIXEL is
the underlying GPIO symbol. Keep application verification flags off until checked.
See [PLATFORMIO_BUILD.md](PLATFORMIO_BUILD.md) for source provenance and build setup.

| Config | Default | Verify before enabling | Pin / reviewer / date |
|---|---|---|---|
| LED_PIN / LED_PIN_VERIFIED | -1 / 0 | Ordinary onboard LED GPIO, polarity; not pixel data pin | Pending |
| RGB_LED_PIN / RGB_LED_VERIFIED | -1 / 0 | Onboard WS2812-compatible pixel, GPIO/color order; core driver test | Pending |
| FAN_PIN / FAN_DRIVER_VERIFIED | -1 / 0 | Available safe low-voltage driver, supply, common GND, polarity | Pending; not required |
| LIGHT_PIN | -1 | Available sensor, ADC-capable GPIO, input <=3.3 V | Pending |
| MOTION_PIN | -1 | Available sensor, active-high compatible voltage | Pending |
| I2C_SDA_PIN / I2C_SCL_PIN | -1 / -1 | Board mapping, 3.3 V bus, pull-ups | Pending |
| SHT31_ADDRESS / USE_SHT31 | 0x44 / 0 | Exact SHT31 module/address, not an assumed DHT/SHT30 | Pending |

Enter verified values in ignored firmware/common/config.local.h, using exactly one
ordinary/RGB LED backend. ACTUATOR_DEMO=1 prevents all physical output writes;
ACTUATOR_DEMO=0 enables only verified backends. No fan driver means no fan capability.
Onboard LED is the fallback actuator; no additional purchase or relay board is required.
SENSOR_DEMO=1 is explicitly demo. Set 0 to omit unavailable real readings and retain
heartbeat/LED operation; absent drivers compile cleanly. Driver code is not evidence
that a module exists. Record availability and both MACs in config/device_inventory.csv.

RGB uses the core 3.0.7 rgbLedWrite API, no extra library. If the actual pixel is not
compatible with that driver/color order, keep RGB_LED_VERIFIED=0 until adapted/tested.
GPIO loads must stay within board limits; never attach motors or 220 V directly.
References: [OhStem](https://wiki.ohstem.vn/yolo_uno/yolo_uno_khoi_lenh/gioi_thieu_yolo_uno),
[core RGB API](https://github.com/espressif/arduino-esp32/blob/3.0.7/cores/esp32/esp32-hal-rgb-led.h).
