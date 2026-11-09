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
#ifndef SENSOR_MAC_BYTES
#define SENSOR_MAC_BYTES {0,0,0,0,0,0}
#endif
#ifndef ACTUATOR_MAC_BYTES
#define ACTUATOR_MAC_BYTES {0,0,0,0,0,0}
#endif
#ifndef SENSOR_DEMO
#define SENSOR_DEMO 1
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
