#include "../common/Sensors.h"
using namespace Classroom;
uint32_t lastSend=0,tick=0;
void setup() {
  Serial.begin(115200);beginSensors();
  if(!beginRadio()) {Serial.println("# radio init failed");return;}
  addPeer(bridgeMac);Serial.printf("# sensor data simulated=%d\n",SENSOR_DEMO);
}
void loop() {
  pollRadio();Frame frame;
  while(incoming && xQueueReceive(incoming,&frame,0)==pdTRUE) {}
  if(millis()-lastSend>=HEARTBEAT_MS) {
    lastSend=millis();JsonDocument doc;envelope(doc,"Room-A","telemetry",SENSOR_DEMO);
    JsonObject values=doc["telemetry"].to<JsonObject>();readSensors(values,tick++);
    if(values.size()==0) {doc.remove("telemetry");doc["type"]="heartbeat";}
    sendJson(bridgeMac,doc);
  }
  delay(1);
}
