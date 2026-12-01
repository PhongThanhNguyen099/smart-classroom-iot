#pragma once
#include <Wire.h>
#include "Protocol.h"
#include "Dht20Reading.h"
namespace Classroom {
uint32_t sensorPowerOn=0,lastDhtPoll=0;
bool dhtStartPending=false,dhtStarted=false;
const char *sensorReadStatus=SENSOR_DEMO?"demo":"disabled";
void beginSensors() {
#if !SENSOR_DEMO && (USE_SHT31 || USE_DHT20)
  Wire.begin(I2C_SDA_PIN,I2C_SCL_PIN);
  Wire.setClock(100000);
  Wire.setTimeOut(10); // Bound I2C transactions; conversion itself is asynchronous.
#endif
  sensorPowerOn=millis();
  if(LIGHT_PIN>=0) {pinMode(LIGHT_PIN,INPUT);analogReadResolution(12);}
  if(MOTION_PIN>=0) pinMode(MOTION_PIN,INPUT);
}
bool sensorPending=false,shtStarted=false;
uint32_t conversionStarted=0;
void startSensorRead(uint32_t now) {
  sensorPending=true;conversionStarted=now;shtStarted=false;
#if !SENSOR_DEMO && USE_DHT20
  dhtStartPending=true;dhtStarted=false;sensorReadStatus="warming_up";
#endif
#if !SENSOR_DEMO && USE_SHT31
  Wire.beginTransmission(SHT31_ADDRESS);Wire.write(0x24);Wire.write(0x00);
  shtStarted=Wire.endTransmission()==0;
  conversionStarted=millis();
#endif
}
bool pollSensorRead(JsonObject values,uint32_t now,uint32_t tick) {
  if(!sensorPending) return false;
#if !SENSOR_DEMO && USE_DHT20
  if(dhtStartPending) {
    // The first request waits for sensor power-up without blocking radio/commands.
    if(now-sensorPowerOn<100) return false;
    dhtStartPending=false;
    if(Wire.requestFrom(uint8_t(0x38),uint8_t(1))!=1) sensorReadStatus="no_response";
    else {
      uint8_t status=Wire.read();
      if(status&0x80) sensorReadStatus="busy_before_request";
      else if((status&0x18)!=0x18) sensorReadStatus="uncalibrated";
      else {
        Wire.beginTransmission(0x38);Wire.write(0xac);Wire.write(0x33);Wire.write(0x00);
        dhtStarted=Wire.endTransmission()==0;
        sensorReadStatus=dhtStarted?"measuring":"trigger_failed";
        conversionStarted=millis();lastDhtPoll=conversionStarted;
      }
    }
  }
  if(dhtStarted) {
    uint32_t elapsed=now-conversionStarted;
    // millis() may advance inside the bounded I2C call above; poll next loop.
    if(elapsed>0x7fffffff || elapsed<80 || now-lastDhtPoll<10) return false;
    lastDhtPoll=now;
    uint8_t data[7];
    size_t count=Wire.requestFrom(uint8_t(0x38),uint8_t(7));
    for(size_t i=0;i<count && i<sizeof(data);i++) data[i]=Wire.read();
    float temperature,humidity;
    Dht20Result result=decodeDht20(data,count,temperature,humidity);
    if(result==Dht20Result::Busy && elapsed<250) return false;
    sensorReadStatus=dht20ResultName(result);
    if(result==Dht20Result::Ok) {values["temperature"]=temperature;values["humidity"]=humidity;}
    dhtStarted=false;
  }
#endif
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
