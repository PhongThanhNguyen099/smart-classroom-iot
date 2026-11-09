#include "../common/Protocol.h"
using namespace Classroom;
String serialLine;
bool discardLine=false;
uint32_t seen[2]={0,0};
bool observed[2]={false,false},online[2]={false,false};
void setup() {
  Serial.begin(115200);serialLine.reserve(MAX_PACKET+1);
  if(!beginRadio()) {Serial.println("# radio init failed; fix config and restart");return;}
  addPeer(sensorMac);addPeer(actuatorMac);
}
void loop() {
  pollRadio();Frame frame;
  while(incoming && xQueueReceive(incoming,&frame,0)==pdTRUE) {
    int node=sameMac(frame.mac,sensorMac)?0:(sameMac(frame.mac,actuatorMac)?1:-1);
    if(node<0) continue;
    JsonDocument doc;
    if(deserializeJson(doc,frame.data,frame.length) || !validUplink(doc)) continue;
    if(strcmp(doc["device"] | "",node==0?"Room-A":"Room-B")) continue;
    seen[node]=millis();observed[node]=true;online[node]=true;
    serializeJson(doc,Serial);Serial.println();
  }
  while(Serial.available()) {
    char c=Serial.read();
    if(c=='\n') {
      if(!discardLine && serialLine.length()) {
        JsonDocument doc;
        if(!deserializeJson(doc,serialLine) && validCommand(doc) &&
           !strcmp(doc["target"] | "","Room-B")) sendJson(actuatorMac,doc);
      }
      serialLine="";discardLine=false;
    } else if(c!='\r' && !discardLine) {
      if(serialLine.length()<MAX_PACKET) serialLine+=c;
      else {discardLine=true;serialLine="";}
    }
  }
  for(int i=0;i<2;i++) if(observed[i] && online[i] && millis()-seen[i]>OFFLINE_MS) {
    online[i]=false;Serial.printf("# node %s inactive\n",i==0?"Room-A":"Room-B");
  }
  delay(1);
}
