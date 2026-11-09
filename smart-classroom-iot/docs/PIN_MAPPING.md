# Pin mapping — no assignments verified

Fill this table from the exact borrowed board schematic and physical module labels.
Do not infer numbers from another ESP32 board or a kit photograph.

| Config key | Default | Required confirmation | Verified pin / reviewer / date |
|---|---|---|---|
| LED_PIN | -1 disabled | LED type (ordinary GPIO vs addressable RGB), current, polarity | Pending |
| FAN_PIN | -1 disabled | Safe driver, supply, common GND, active level | Pending |
| LIGHT_PIN | -1 disabled | ADC-capable GPIO, input <=3.3 V, raw range | Pending |
| MOTION_PIN | -1 disabled | Digital signal voltage and polarity | Pending |
| I2C_SDA_PIN | -1 disabled | Board SDA and actual sensor interface | Pending |
| I2C_SCL_PIN | -1 disabled | Board SCL, pull-ups, 3.3 V logic | Pending |
| SHT31_ADDRESS | 0x44, driver disabled | Exact SHT31 module/address confirmed, not assumed | Pending |

Configuration lives in ignored `firmware/common/config.local.h`; share verified
nonsecret lab mapping through inventory/documentation, not a permanent board MAC
hardcoded into sketches. `LED_ACTIVE_LEVEL` and `FAN_ACTIVE_LEVEL` are configurable.
If the onboard LED is an addressable RGB pixel, do not use digitalWrite on its data
pin; leave LED_PIN=-1 until adding and testing the correct driver. A safe demonstration
may consist entirely of software actuator state and must be labeled accordingly.

USE_SHT31=0, SENSOR_DEMO=1 by default. Driver availability is not hardware availability.
No plan requires buying a sensor. If nothing compatible is loaned, show transport
demo + explicitly describe missing real environmental measurements in the report.
