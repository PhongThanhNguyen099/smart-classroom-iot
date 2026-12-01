#include "../../common/Dht20Reading.h"

// Compile-time checks run in every Classroom build, with no firmware runtime cost.
// Fixed frames exercise bit packing, signed temperatures and rejection paths.
namespace {
using namespace Classroom;
constexpr bool validReadings() {
  const uint8_t room[7]={0x18,0x80,0,0x06,0,0,0x23};
  const uint8_t cold[7]={0x18,0x40,0,0x02,0,0,0x78};
  float temperature=0,humidity=0;
  if(decodeDht20(room,7,temperature,humidity)!=Dht20Result::Ok || temperature!=25 || humidity!=50) return false;
  return decodeDht20(cold,7,temperature,humidity)==Dht20Result::Ok && temperature==-25 && humidity==25;
}
constexpr bool rejectsBadFrames() {
  const uint8_t corrupt[7]={0x18,0x80,0,0x06,0,0,0x22};
  const uint8_t busy[7]={0x98,0x80,0,0x06,0,0,0};
  const uint8_t uncalibrated[7]={0,0x80,0,0x06,0,0,0x7c};
  const uint8_t invalidRange[7]={0x18,0,0,0,0,0,0x35};
  float temperature=7,humidity=8;
  return decodeDht20(nullptr,7,temperature,humidity)==Dht20Result::ShortFrame &&
         decodeDht20(corrupt,6,temperature,humidity)==Dht20Result::ShortFrame &&
         decodeDht20(corrupt,7,temperature,humidity)==Dht20Result::CrcError &&
         decodeDht20(busy,7,temperature,humidity)==Dht20Result::Busy &&
         decodeDht20(uncalibrated,7,temperature,humidity)==Dht20Result::Uncalibrated &&
         decodeDht20(invalidRange,7,temperature,humidity)==Dht20Result::OutOfRange &&
         temperature==7 && humidity==8;
}
static_assert(validReadings(),"DHT20 temperature/humidity conversion failed");
static_assert(rejectsBadFrames(),"DHT20 invalid-frame handling failed");
}
