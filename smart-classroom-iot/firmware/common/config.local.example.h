#pragma once
// No board MAC or GPIO is assumed. Replace all zeros using each board's boot log.
#define BRIDGE_MAC_BYTES {0,0,0,0,0,0}
#define CLASSROOM_MAC_BYTES {0,0,0,0,0,0}
#define CLASSROOM_CHANNEL 1
#define SENSOR_DEMO 1
#define ACTUATOR_DEMO 1
#define HEARTBEAT_INTERVAL_MS 2000
#define SENSOR_INTERVAL_MS 2000
#define LED_PIN_VERIFIED 0
#define LED_PIN -1
#define LED_STARTUP_CHECK 0
#define RGB_LED_VERIFIED 0
#define RGB_LED_PIN -1
#define FAN_DRIVER_VERIFIED 0
#define FAN_PIN -1
#define LIGHT_PIN -1
#define MOTION_PIN -1
#define USE_SHT31 0
#define USE_DHT20 0
#define SENSOR_BENCH_MODE 0
#define SENSOR_SERIAL_DEBUG 0
#define I2C_SDA_PIN -1
#define I2C_SCL_PIN -1
