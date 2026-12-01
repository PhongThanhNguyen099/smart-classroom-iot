#include "../common/Sensors.h"
#include "../common/ActuatorState.h"
#if RGB_LED_VERIFIED
#include <esp32-hal-rgb-led.h>
#endif
using namespace Classroom;

constexpr bool NODE_SIMULATED=SENSOR_DEMO || ACTUATOR_DEMO;
constexpr bool HAS_LED=ACTUATOR_DEMO || LED_PIN_VERIFIED || RGB_LED_VERIFIED;
constexpr bool HAS_FAN=ACTUATOR_DEMO || FAN_DRIVER_VERIFIED;
constexpr bool HAS_RGB=ACTUATOR_DEMO || RGB_LED_VERIFIED;
constexpr uint8_t OUTPUT_CAP=(HAS_LED?CAP_LED:0)|(HAS_FAN?CAP_FAN:0)|(HAS_RGB?CAP_RGB:0);
bool ledState=false,fanState=false,autoMode=false;
uint8_t rgb[3]={0,0,0},sensorCap=0;
uint32_t lastHeartbeat=0,lastSample=0,tick=0;
bool firstSample=true;
CachedAck cache[32]{};
uint8_t nextSlot=0;
JsonDocument sensorDocument;

void applyOutputs() {
#if !ACTUATOR_DEMO
#if LED_PIN_VERIFIED
  digitalWrite(LED_PIN,ledState?LED_ACTIVE_LEVEL:!LED_ACTIVE_LEVEL);
#endif
#if FAN_DRIVER_VERIFIED
  digitalWrite(FAN_PIN,fanState?FAN_ACTIVE_LEVEL:!FAN_ACTIVE_LEVEL);
#endif
#if RGB_LED_VERIFIED
  // Verified single WS2812-compatible pixel, using the pinned ESP32 core's driver.
  rgbLedWrite(RGB_LED_PIN,ledState?rgb[0]:0,ledState?rgb[1]:0,ledState?rgb[2]:0);
#endif
#endif
}
void outputValues(JsonObject values) {
  if(HAS_LED) values["led"]=ledState;
  if(HAS_FAN) values["fan"]=fanState;
  values["mode"]=autoMode?"AUTO":"MANUAL";
  if(HAS_RGB) {JsonArray color=values["rgb"].to<JsonArray>();for(uint8_t c:rgb) color.add(c);}
}
void publishState() {
  JsonDocument doc;envelope(doc,CLASSROOM_DEVICE_ID,"state",NODE_SIMULATED);
  outputValues(doc["telemetry"].to<JsonObject>());sendJson(bridgeMac,doc);
}
void publishHeartbeat() {
  JsonDocument doc;envelope(doc,CLASSROOM_DEVICE_ID,"heartbeat",NODE_SIMULATED);
  doc["cap"]=sensorCap|OUTPUT_CAP;
  doc["demo"]=(SENSOR_DEMO?sensorCap:0)|(ACTUATOR_DEMO?OUTPUT_CAP:0);
  sendJson(bridgeMac,doc);
}
void publishError(const char *code) {
  JsonDocument doc;envelope(doc,CLASSROOM_DEVICE_ID,"error",NODE_SIMULATED);
  doc["code"]=code;sendJson(bridgeMac,doc);
}
void ack(const CachedAck &item) {
  JsonDocument doc;envelope(doc,CLASSROOM_DEVICE_ID,"ack",NODE_SIMULATED);
  doc["id"]=item.id;doc["status"]=item.success?"success":"rejected";
  // One requested field per ACK leaves headroom for worst-case seq/uptime and RGB.
  JsonObject values=doc["telemetry"].to<JsonObject>();
  switch(item.kind) {
    case CommandKind::Led: values["led"]=item.led;break;
    case CommandKind::Fan: values["fan"]=item.fan;break;
    case CommandKind::Mode: values["mode"]=item.automatic?"AUTO":"MANUAL";break;
    case CommandKind::Rgb: {
      JsonArray color=values["rgb"].to<JsonArray>();for(uint8_t c:item.rgb) color.add(c);break;
    }
  }
  sendJson(bridgeMac,doc);
}
void handleCommand(JsonDocument &doc) {
  const char *id=doc["id"];
  for(auto &item:cache) if(!strcmp(item.id,id)) {ack(item);return;}
  const char *method=doc["method"];
  CachedAck &item=cache[nextSlot++%32];
  item.kind=!strcmp(method,"setLed")?CommandKind::Led:!strcmp(method,"setFan")?CommandKind::Fan:
            !strcmp(method,"setRgb")?CommandKind::Rgb:CommandKind::Mode;
  item.success=true;
  switch(item.kind) {
    case CommandKind::Led:
      item.success=HAS_LED;
      if(item.success) {
        ledState=doc["value"].as<bool>();
        if(ledState && !rgb[0] && !rgb[1] && !rgb[2]) rgb[0]=rgb[1]=rgb[2]=16;
      }
      break;
    case CommandKind::Fan: item.success=HAS_FAN;if(item.success) fanState=doc["value"].as<bool>();break;
    case CommandKind::Mode: autoMode=!strcmp(doc["value"] | "","AUTO");break;
    case CommandKind::Rgb:
      item.success=HAS_RGB;
      if(item.success) {for(int i=0;i<3;i++) rgb[i]=doc["value"][i].as<uint8_t>();ledState=rgb[0]||rgb[1]||rgb[2];}
      break;
  }
  applyOutputs();strlcpy(item.id,id,sizeof(item.id));
  item.led=ledState;item.fan=fanState;item.automatic=autoMode;
  memcpy(item.rgb,rgb,sizeof(rgb));ack(item);publishState();
}
void setup() {
  Serial.begin(115200);
#if !ACTUATOR_DEMO && LED_PIN_VERIFIED
  digitalWrite(LED_PIN,!LED_ACTIVE_LEVEL);pinMode(LED_PIN,OUTPUT);
#if LED_STARTUP_CHECK
  // Boot-only visual check, before radio or command handling starts.
  for(int n=0;n<2;n++) {
    digitalWrite(LED_PIN,LED_ACTIVE_LEVEL);delay(200);
    digitalWrite(LED_PIN,!LED_ACTIVE_LEVEL);delay(150);
  }
#endif
#endif
#if !ACTUATOR_DEMO && FAN_DRIVER_VERIFIED
  digitalWrite(FAN_PIN,!FAN_ACTIVE_LEVEL);pinMode(FAN_PIN,OUTPUT);
#endif
  applyOutputs();beginSensors();
  if(!SENSOR_BENCH_MODE) {
    if(!beginRadio()) {Serial.println("# radio init failed; fix config and restart");return;}
    addPeer(bridgeMac);
  }
  Serial.printf("# sensor_bench=%d; DHT20=%d SDA=%d SCL=%d; light GPIO%d; PIR GPIO%d\n",
                SENSOR_BENCH_MODE,USE_DHT20,I2C_SDA_PIN,I2C_SCL_PIN,LIGHT_PIN,MOTION_PIN);
  Serial.printf("# %s simulated=%d; sensor_demo=%d actuator_demo=%d\n",CLASSROOM_DEVICE_ID,NODE_SIMULATED,SENSOR_DEMO,ACTUATOR_DEMO);
  publishHeartbeat();publishState();
}
void loop() {
  pollRadio();Frame frame;
  // Queues are bounded; at most 10 frames per loop so sampling/heartbeat cannot starve.
  for(int n=0;n<10 && incoming && xQueueReceive(incoming,&frame,0)==pdTRUE;n++) {
    if(!sameMac(frame.mac,bridgeMac)) continue;
    JsonDocument doc;
    if(deserializeJson(doc,frame.data,frame.length) || !validCommand(doc) ||
       strcmp(doc["target"] | "",CLASSROOM_DEVICE_ID)) continue;
    handleCommand(doc);
  }
  uint32_t now=millis();
  if(!sensorPending && (firstSample || now-lastSample>=SENSOR_INTERVAL_MS)) {
    firstSample=false;lastSample=now;sensorDocument.clear();
    sensorDocument["telemetry"].to<JsonObject>();startSensorRead(now);
  }
  if(pollSensorRead(sensorDocument["telemetry"].as<JsonObject>(),now,tick)) {
    tick++;
#if SENSOR_SERIAL_DEBUG
    // Repeat readings so USB re-enumeration cannot hide the only useful boot line.
    if(Serial) {
      Serial.print("# sensors ");serializeJson(sensorDocument["telemetry"],Serial);
      Serial.printf(" | DHT20=%s | sensor_demo=%d | bench=%d\n",sensorReadStatus,SENSOR_DEMO,SENSOR_BENCH_MODE);
    }
#endif
    uint8_t cap=sensorCapabilities(sensorDocument["telemetry"].as<JsonObject>());
    if(sensorCap && !cap) publishError("sensor_unavailable");
    sensorCap=cap;
    publishHeartbeat(); // Capabilities precede measurements and follow driver failures.
    if(sensorCap) {
      envelope(sensorDocument,CLASSROOM_DEVICE_ID,"telemetry",NODE_SIMULATED);
      sendJson(bridgeMac,sensorDocument);
    }
  }
  if(now-lastHeartbeat>=HEARTBEAT_MS) {
    lastHeartbeat=now;publishHeartbeat();publishState();
  }
  delay(1);
}
