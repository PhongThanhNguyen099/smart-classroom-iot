#include "../common/Protocol.h"
#include "../common/ActuatorState.h"
using namespace Classroom;
bool ledState=false,fanState=false,autoMode=false;
constexpr bool SIMULATED_OUTPUT=LED_PIN<0 || FAN_PIN<0;
uint32_t lastSend=0;
CachedAck cache[32]{};
uint8_t nextSlot=0;
void values(JsonDocument &doc,bool led,bool fan,bool automatic) {
  doc["telemetry"]["led"]=led;doc["telemetry"]["fan"]=fan;
  doc["telemetry"]["mode"]=automatic?"AUTO":"MANUAL";
}
void ack(const CachedAck &item) {
  JsonDocument doc;envelope(doc,"Room-B","ack",SIMULATED_OUTPUT);
  doc["id"]=item.id;doc["status"]=item.success?"success":"rejected";
  values(doc,item.led,item.fan,item.automatic);sendJson(bridgeMac,doc);
}
void applyOutputs() {
  if(LED_PIN>=0) digitalWrite(LED_PIN,ledState?LED_ACTIVE_LEVEL:!LED_ACTIVE_LEVEL);
  if(FAN_PIN>=0) digitalWrite(FAN_PIN,fanState?FAN_ACTIVE_LEVEL:!FAN_ACTIVE_LEVEL);
}
void setup() {
  Serial.begin(115200);
  if(LED_PIN>=0) pinMode(LED_PIN,OUTPUT);
  if(FAN_PIN>=0) pinMode(FAN_PIN,OUTPUT);
  applyOutputs();
  if(!beginRadio()) {Serial.println("# radio init failed");return;}
  addPeer(bridgeMac);Serial.printf("# logical or mixed actuator simulated=%d\n",SIMULATED_OUTPUT);
}
void loop() {
  pollRadio();Frame frame;
  while(incoming && xQueueReceive(incoming,&frame,0)==pdTRUE) {
    if(!sameMac(frame.mac,bridgeMac)) continue;
    JsonDocument doc;
    if(deserializeJson(doc,frame.data,frame.length) || !validCommand(doc) || strcmp(doc["target"] | "","Room-B")) continue;
    const char *id=doc["id"];
    CachedAck *previous=nullptr;
    for(auto &item:cache) if(!strcmp(item.id,id)) {previous=&item;break;}
    if(previous) {ack(*previous);continue;}
    const char *method=doc["method"];
    if(!strcmp(method,"setLed")) ledState=doc["value"].as<bool>();
    else if(!strcmp(method,"setFan")) fanState=doc["value"].as<bool>();
    else if(!strcmp(method,"setMode")) autoMode=!strcmp(doc["value"] | "","AUTO");
    applyOutputs();CachedAck &item=cache[nextSlot++%32];
    strlcpy(item.id,id,sizeof(item.id));item.led=ledState;item.fan=fanState;
    item.automatic=autoMode;item.success=true;ack(item);
  }
  if(millis()-lastSend>=HEARTBEAT_MS) {
    lastSend=millis();JsonDocument doc;envelope(doc,"Room-B","state",SIMULATED_OUTPUT);
    values(doc,ledState,fanState,autoMode);sendJson(bridgeMac,doc);
  }
  delay(1);
}
