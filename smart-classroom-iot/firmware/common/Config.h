#pragma once
// Copy config.local.example.h to config.local.h AFTER verifying borrowed hardware.
#if __has_include("config.local.h")
#include "config.local.h"
#endif
#ifndef CLASSROOM_CHANNEL
#define CLASSROOM_CHANNEL 1
#endif
#ifndef BRIDGE_MAC_BYTES
#define BRIDGE_MAC_BYTES {0,0,0,0,0,0}
#endif
#ifndef CLASSROOM_MAC_BYTES
#define CLASSROOM_MAC_BYTES {0,0,0,0,0,0}
#endif
#define CLASSROOM_DEVICE_ID "classroom-node-01"
#define BRIDGE_DEVICE_ID "bridge-node-01"
#ifndef HEARTBEAT_INTERVAL_MS
#define HEARTBEAT_INTERVAL_MS 2000
#endif
#ifndef SENSOR_INTERVAL_MS
#define SENSOR_INTERVAL_MS 2000
#endif
#ifndef SENSOR_DEMO
#define SENSOR_DEMO 1
#endif
#ifndef ACTUATOR_DEMO
#define ACTUATOR_DEMO 1
#endif
// Set only after checking the actual board, schematic and polarity.
#ifndef LED_PIN_VERIFIED
#define LED_PIN_VERIFIED 0
#endif
#ifndef RGB_LED_VERIFIED
#define RGB_LED_VERIFIED 0
#endif
#ifndef RGB_LED_PIN
#define RGB_LED_PIN -1
#endif
#ifndef FAN_DRIVER_VERIFIED
#define FAN_DRIVER_VERIFIED 0
#endif
#ifndef LIGHT_PIN
#define LIGHT_PIN -1
#endif
#ifndef MOTION_PIN
#define MOTION_PIN -1
#endif
#ifndef LED_PIN
#define LED_PIN -1
#endif
#ifndef FAN_PIN
#define FAN_PIN -1
#endif
#ifndef LED_ACTIVE_LEVEL
#define LED_ACTIVE_LEVEL HIGH
#endif
#ifndef FAN_ACTIVE_LEVEL
#define FAN_ACTIVE_LEVEL HIGH
#endif
// Optional SHT31 driver: enable only if that exact module is confirmed.
#ifndef USE_SHT31
#define USE_SHT31 0
#endif
#ifndef I2C_SDA_PIN
#define I2C_SDA_PIN -1
#endif
#ifndef I2C_SCL_PIN
#define I2C_SCL_PIN -1
#endif
#ifndef SHT31_ADDRESS
#define SHT31_ADDRESS 0x44
#endif
static_assert(CLASSROOM_CHANNEL>=1 && CLASSROOM_CHANNEL<=11,"Use a legal shared Wi-Fi channel");
static_assert(!USE_SHT31 || (I2C_SDA_PIN>=0 && I2C_SCL_PIN>=0),"Confirm I2C pins first");
static_assert(!LED_PIN_VERIFIED || LED_PIN>=0,"Confirm LED pin first");
static_assert(!RGB_LED_VERIFIED || RGB_LED_PIN>=0,"Confirm RGB LED pin first");
static_assert(!FAN_DRIVER_VERIFIED || FAN_PIN>=0,"Confirm safe fan driver first");
static_assert(!(LED_PIN_VERIFIED && RGB_LED_VERIFIED),"Choose one verified onboard LED backend");
static_assert(HEARTBEAT_INTERVAL_MS>=100 && SENSOR_INTERVAL_MS>=100,"Intervals must be >=100ms");
