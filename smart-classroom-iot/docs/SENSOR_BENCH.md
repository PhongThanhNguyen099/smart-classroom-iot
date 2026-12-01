# Test DHT20, analog light and PIR with one USB cable

Use the Classroom board (recorded as COM5), not the Bridge. Disconnect power before
changing wiring. The checked Grove connections are DHT20 -> I2C2, analog light ->
A1-A0 (SIG=A0), OhStem Grove PIR -> D4-D3 (SIG=D3). Three-pin PIR modules and I2C
light sensors need their own wiring/driver; do not substitute them silently.

The OhStem [YoloUNO pinout](https://wiki.ohstem.vn/images/yolo_uno/yolo_uno_khoi_lenh/images/so_do_chan.jpg)
maps SDA=GPIO11, SCL=GPIO12, A0=GPIO1 and **D3=GPIO6**, not GPIO3. These match the
ports photographed for this session. Physical readings still need bench validation.

Set these options in ignored firmware/common/config.local.h for this bench:

```cpp
#define SENSOR_DEMO 0
#define ACTUATOR_DEMO 1
#define USE_DHT20 1
#define USE_SHT31 0
#define I2C_SDA_PIN 11
#define I2C_SCL_PIN 12
#define LIGHT_PIN 1
#define MOTION_PIN 6
#define SENSOR_BENCH_MODE 1
#define SENSOR_SERIAL_DEBUG 1
```

SENSOR_BENCH_MODE disables Classroom radio initialization, so no powered Bridge is
needed and missing-peer retry logs do not obscure measurements. This mode does not
feed the Gateway/dashboard. Output writes remain disabled by ACTUATOR_DEMO=1.

From the smart-classroom-iot directory, reconnect Classroom USB, close other serial
apps, check its port and upload. Replace COM5 if Windows assigns another port:

```powershell
.\.venv-firmware\Scripts\pio.exe device list
.\.venv-firmware\Scripts\pio.exe run -d firmware/classroom_node -e classroom_node -t upload --upload-port COM5
.\.venv-firmware\Scripts\pio.exe device monitor -d firmware/classroom_node -e classroom_node --port COM5 --baud 115200
```

Every two seconds, after the sensor conversion, expect a line shaped like this
(the numbers are illustrative, not observed measurements):

```text
# sensors {"temperature":28.5,"humidity":65.2,"light":1200,"motion":false} | DHT20=ok | sensor_demo=0 | bench=1
```

Readings repeat, so missing the USB boot banner does not require another reset.
Cover/uncover the light sensor and check that raw ADC changes; it is not lux.
Let PIR settle after power-up, then move in front of it and look for motion=true.
PIR detects motion, not continuous human occupancy. Temperature/humidity should be
plausible and change slowly; do not wet or blow moisture directly onto the sensor.

The DHT20 driver uses address 0x38, a 100 ms power-up guard, an asynchronous 80 ms
conversion wait, bounded busy polling, calibration/status checks and CRC-8. It uses
Wire from the existing core and adds no downloaded library. Missing or invalid
temperature/humidity are omitted, never replaced by demo data. Light/PIR continue
to be sampled when DHT20 fails. See the [Aosong DHT20 datasheet](https://www.aosong.com/userfiles/files/media/DHT20%E4%BA%A7%E5%93%81%E8%A7%84%E6%A0%BC%E4%B9%A6%EF%BC%88%E4%B8%AD%E6%96%87%EF%BC%89_A1.pdf).

| DHT20 status | Meaning / next check |
|---|---|
| ok | Valid calibrated frame and CRC received |
| no_response / trigger_failed | Check I2C2 connector, module power, SDA/SCL and 0x38 address |
| short_frame / crc_error | Check connector/contact and bus; power off before reseating |
| busy_before_request / busy_timeout | Sensor not ready; retry/power-cycle and inspect wiring |
| uncalibrated | Sensor status is not ready/calibrated; power-cycle and inspect module before accepting readings |
| out_of_range | Frame is outside DHT20's -40..80 C range; not published |

For the two-board demo later, set SENSOR_BENCH_MODE=0, rebuild and upload Classroom.
SENSOR_SERIAL_DEBUG can be 0 to silence diagnostics. Retain SENSOR_DEMO=0 and the
real sensor pins. Power both boards, connect Bridge to the Gateway, and use
SIMULATION_MODE=false / SERIAL_PORT=COM4. ACTUATOR_DEMO=1 still labels the node as
mixed; environmental fields are real while LED/fan/RGB remain demo.

Validation: the firmware build runs compile-time checks for known temperature/RH
frames, negative temperature, CRC failure, busy/uncalibrated/short frames, range
rejection and unchanged caller values on failure. Build success does not verify
actual sensors, USB output or physical wiring.
