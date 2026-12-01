#pragma once
#include <Wire.h>
#include "Protocol.h"
namespace Classroom {
uint8_t crc8(const uint8_t *data,size_t len) {
  uint8_t crc=0xff;
  while(len--) {crc^=*data++;for(int i=0;i<8;i++) crc=(crc&0x80)?(crc<<1)^0x31:crc<<1;}
  return crc;
}
void beginSensors() {
#if USE_SHT31
  Wire.begin(I2C_SDA_PIN,I2C_SCL_PIN);
  Wire.setTimeOut(10); // Bound I2C transactions; conversion itself is asynchronous.
#endif
  if(LIGHT_PIN>=0) {pinMode(LIGHT_PIN,INPUT);analogReadResolution(12);}
  if(MOTION_PIN>=0) pinMode(MOTION_PIN,INPUT);
}
bool sensorPending=false,shtStarted=false;
uint32_t conversionStarted=0;
void startSensorRead(uint32_t now) {
  sensorPending=true;conversionStarted=now;shtStarted=false;
#if !SENSOR_DEMO && USE_SHT31
  Wire.beginTransmission(SHT31_ADDRESS);Wire.write(0x24);Wire.write(0x00);
  shtStarted=Wire.endTransmission()==0;
  conversionStarted=millis();
#endif
}
bool pollSensorRead(JsonObject values,uint32_t now,uint32_t tick) {
  if(!sensorPending) return false;
#if !SENSOR_DEMO && USE_SHT31
  if(now-conversionStarted<16) return false;
#endif
  sensorPending=false;
#if SENSOR_DEMO
  values["temperature"]=27.0f+(tick%9);values["humidity"]=60+(tick%20);
  values["light"]=100+(tick%8)*40;values["motion"]=(tick%6)<3;
#else
  // Missing/failed measurements are omitted, never replaced by fake readings.
#if USE_SHT31
  if(shtStarted) {
    if(Wire.requestFrom(static_cast<uint8_t>(SHT31_ADDRESS),static_cast<uint8_t>(6))==6) {
      uint8_t b[6];for(int i=0;i<6;i++) b[i]=Wire.read();
      if(crc8(b,2)==b[2] && crc8(b+3,2)==b[5]) {
        values["temperature"]=-45.0f+175.0f*((b[0]<<8)|b[1])/65535.0f;
        values["humidity"]=100.0f*((b[3]<<8)|b[4])/65535.0f;
      }
    }
  }
#endif
  if(LIGHT_PIN>=0) values["light"]=analogRead(LIGHT_PIN); // Raw ADC, not lux.
  if(MOTION_PIN>=0) values["motion"]=digitalRead(MOTION_PIN)==HIGH;
#endif
  return true;
}
uint8_t sensorCapabilities(JsonObject values) {
  uint8_t cap=0;
  if(!values["temperature"].isNull()) cap|=CAP_TEMP;
  if(!values["humidity"].isNull()) cap|=CAP_HUMIDITY;
  if(!values["light"].isNull()) cap|=CAP_LIGHT;
  if(!values["motion"].isNull()) cap|=CAP_MOTION;
  return cap;
}
}
