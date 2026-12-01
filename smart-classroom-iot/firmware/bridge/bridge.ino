#include "../common/Protocol.h"
using namespace Classroom;
String serialLine;
bool discardLine=false;
uint32_t lastSeen=0;
bool observed=false,online=false;
void setup() {
  Serial.begin(115200);serialLine.reserve(MAX_PACKET+1);
  if(!beginRadio()) {Serial.println("# radio init failed; fix config and restart");return;}
  addPeer(classroomMac);
}
void loop() {
  pollRadio();Frame frame;
  for(int n=0;n<10 && incoming && xQueueReceive(incoming,&frame,0)==pdTRUE;n++) {
    if(!sameMac(frame.mac,classroomMac)) continue;
    JsonDocument doc;
    if(deserializeJson(doc,frame.data,frame.length) || !validUplink(doc)) continue;
    if(strcmp(doc["device"] | "",CLASSROOM_DEVICE_ID)) continue;
    lastSeen=millis();observed=true;online=true;
    serializeJson(doc,Serial);Serial.println();
  }
  for(int n=0;n<512 && Serial.available();n++) {
    char c=Serial.read();
    if(c=='\n') {
      if(!discardLine && serialLine.length()) {
        JsonDocument doc;
        if(!deserializeJson(doc,serialLine) && validCommand(doc) &&
           !strcmp(doc["target"] | "",CLASSROOM_DEVICE_ID)) sendJson(classroomMac,doc);
      }
      serialLine="";discardLine=false;
    } else if(c!='\r' && !discardLine) {
      if(serialLine.length()<MAX_PACKET) serialLine+=c;
      else {discardLine=true;serialLine="";}
    }
  }
  if(observed && online && millis()-lastSeen>OFFLINE_MS) {
    online=false;Serial.printf("# node %s inactive\n",CLASSROOM_DEVICE_ID);
  }
  delay(1);
}
