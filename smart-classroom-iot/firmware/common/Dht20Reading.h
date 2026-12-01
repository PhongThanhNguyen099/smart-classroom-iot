#pragma once
#include <cstddef>
#include <cstdint>

namespace Classroom {
constexpr uint8_t crc8(const uint8_t *data,size_t len) {
  uint8_t crc=0xff;
  while(len--) {crc^=*data++;for(int i=0;i<8;i++) crc=(crc&0x80)?(crc<<1)^0x31:crc<<1;}
  return crc;
}
enum class Dht20Result { Ok, ShortFrame, Busy, Uncalibrated, CrcError, OutOfRange };
inline const char *dht20ResultName(Dht20Result result) {
  switch(result) {
    case Dht20Result::Ok:return "ok";
    case Dht20Result::ShortFrame:return "short_frame";
    case Dht20Result::Busy:return "busy_timeout";
    case Dht20Result::Uncalibrated:return "uncalibrated";
    case Dht20Result::CrcError:return "crc_error";
    default:return "out_of_range";
  }
}
// Aosong DHT20: status + 20-bit RH + 20-bit temperature + CRC-8/0x31.
// Reject invalid data before changing the caller's readings.
constexpr Dht20Result decodeDht20(const uint8_t *data,size_t length,float &temperature,float &humidity) {
  if(!data || length!=7) return Dht20Result::ShortFrame;
  if(data[0]&0x80) return Dht20Result::Busy;
  if(crc8(data,6)!=data[6]) return Dht20Result::CrcError;
  if((data[0]&0x18)!=0x18) return Dht20Result::Uncalibrated;
  uint32_t rawHumidity=(uint32_t(data[1])<<12)|(uint32_t(data[2])<<4)|(data[3]>>4);
  uint32_t rawTemperature=(uint32_t(data[3]&0x0f)<<16)|(uint32_t(data[4])<<8)|data[5];
  float t=rawTemperature*(200.0f/1048576.0f)-50.0f;
  float h=rawHumidity*(100.0f/1048576.0f);
  if(t < -40.0f || t > 80.0f || h < 0.0f || h > 100.0f) return Dht20Result::OutOfRange;
  temperature=t;humidity=h;
  return Dht20Result::Ok;
}
}
