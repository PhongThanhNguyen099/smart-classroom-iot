#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <esp_arduino_version.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include "Config.h"
#include "ProtocolRules.h"
#if ESP_ARDUINO_VERSION_MAJOR != 3 || ESP_ARDUINO_VERSION_MINOR != 0 || ESP_ARDUINO_VERSION_PATCH != 7
#error "Use Arduino ESP32 core 3.0.7; callback signatures differ in other releases."
#endif

namespace Classroom {
constexpr size_t MAX_PACKET=250;
constexpr uint32_t HEARTBEAT_MS=HEARTBEAT_INTERVAL_MS, OFFLINE_MS=15000;
uint8_t bridgeMac[6]=BRIDGE_MAC_BYTES;
uint8_t classroomMac[6]=CLASSROOM_MAC_BYTES;
constexpr uint8_t CAP_TEMP=1,CAP_HUMIDITY=2,CAP_LIGHT=4,CAP_MOTION=8,CAP_LED=16,CAP_FAN=32,CAP_RGB=64;
uint32_t sequence=0;
bool configured(const uint8_t *mac) {
  uint8_t bits=0;for(int i=0;i<6;i++) bits|=mac[i];
  return bits!=0 && !(mac[0]&1);
}
bool sameMac(const uint8_t *a,const uint8_t *b) {return memcmp(a,b,6)==0;}
bool validCommand(JsonDocument &doc) {
  const char *method=doc["method"] | "";
  if(!doc["v"].is<int>() || doc["v"].as<int>()!=1 || strcmp(doc["type"] | "","command") ||
     !validId(doc["target"] | "") || !validCommandId(doc["id"] | "")) return false;
  if(!strcmp(method,"setLed") || !strcmp(method,"setFan")) return doc["value"].is<bool>();
  if(!strcmp(method,"setMode")) {
    const char *mode=doc["value"] | "";return !strcmp(mode,"AUTO") || !strcmp(mode,"MANUAL");
  }
  if(!strcmp(method,"setRgb")) {
    if(!doc["value"].is<JsonArray>() || doc["value"].size()!=3) return false;
    for(JsonVariant c:doc["value"].as<JsonArray>())
      if(!c.is<int>() || c.as<int>()<0 || c.as<int>()>255) return false;
    return true;
  }
  return false;
}
void envelope(JsonDocument &doc,const char *device,const char *type,bool simulated) {
  doc["v"]=1;doc["device"]=device;doc["type"]=type;
  doc["seq"]=++sequence;doc["ts"]=millis();doc["simulated"]=simulated;
}
bool validUplink(JsonDocument &doc) {
  const char *type=doc["type"] | "";
  if(!doc["v"].is<int>() || doc["v"].as<int>()!=1 || !validId(doc["device"] | "") ||
     !doc["seq"].is<uint32_t>() || !doc["ts"].is<uint32_t>() || !doc["simulated"].is<bool>()) return false;
  if(doc["cap"].isNull()!=doc["demo"].isNull()) return false;
  if(!doc["cap"].isNull()) {
    if(!doc["cap"].is<uint8_t>() || !doc["demo"].is<uint8_t>()) return false;
    uint8_t cap=doc["cap"],demo=doc["demo"];
    if(cap>127 || demo>127 || (demo&~cap) || (demo && !doc["simulated"].as<bool>())) return false;
  }
  if(!strcmp(type,"error")) return validId(doc["code"] | "");
  if(!strcmp(type,"heartbeat")) return doc["telemetry"].isNull() || doc["telemetry"].is<JsonObject>();
  if(strcmp(type,"telemetry") && strcmp(type,"state") && strcmp(type,"ack")) return false;
  if(!doc["telemetry"].is<JsonObject>() || doc["telemetry"].size()==0) return false;
  if(!strcmp(type,"ack")) return validCommandId(doc["id"] | "") &&
    (!strcmp(doc["status"] | "","success") || !strcmp(doc["status"] | "","rejected"));
  return true; // Python also checks telemetry field types and ranges.
}
struct Frame {uint8_t mac[6];uint16_t length;char data[MAX_PACKET+1];};
QueueHandle_t incoming=nullptr,outgoing=nullptr;
volatile bool txDone=false,txSuccess=false;
volatile uint32_t rxDropped=0;
bool radioReady=false;
// Wi-Fi callback only copies packets. Parse JSON and operate GPIO in loop().
void receive(const esp_now_recv_info_t *info,const uint8_t *data,int length) {
  if(!info || length<=0 || length>static_cast<int>(MAX_PACKET)) return;
  Frame frame{};memcpy(frame.mac,info->src_addr,6);frame.length=length;
  memcpy(frame.data,data,length);frame.data[length]='\0';
  if(!incoming || xQueueSend(incoming,&frame,0)!=pdTRUE) rxDropped++;
}
void sent(const uint8_t *,esp_now_send_status_t status) {
  txSuccess=status==ESP_NOW_SEND_SUCCESS;txDone=true;
}
bool addPeer(const uint8_t *mac) {
  if(!configured(mac)) return false;
  esp_now_peer_info_t peer{};memcpy(peer.peer_addr,mac,6);peer.channel=CLASSROOM_CHANNEL;
  peer.ifidx=WIFI_IF_STA;peer.encrypt=false;
  return esp_now_is_peer_exist(mac) || esp_now_add_peer(&peer)==ESP_OK;
}
bool beginRadio() {
  WiFi.mode(WIFI_STA);WiFi.setSleep(false);
  Serial.printf("# STA MAC %s; channel %d\n",WiFi.macAddress().c_str(),CLASSROOM_CHANNEL);
  if(esp_wifi_set_channel(CLASSROOM_CHANNEL,WIFI_SECOND_CHAN_NONE)!=ESP_OK) return false;
  incoming=xQueueCreate(10,sizeof(Frame));outgoing=xQueueCreate(10,sizeof(Frame));
  if(!incoming || !outgoing || esp_now_init()!=ESP_OK) return false;
  esp_now_register_recv_cb(receive);esp_now_register_send_cb(sent);radioReady=true;
  return true;
}
bool sendJson(const uint8_t *mac,JsonDocument &doc) {
  if(!radioReady || !configured(mac)) return false;
  size_t length=measureJson(doc);
  if(!length || length>MAX_PACKET) {Serial.println("# packet exceeds ESP-NOW cap");return false;}
  Frame frame{};memcpy(frame.mac,mac,6);frame.length=length;
  serializeJson(doc,frame.data,sizeof(frame.data));
  if(xQueueSend(outgoing,&frame,0)!=pdTRUE) {Serial.println("# tx queue full");return false;}
  return true;
}
void pollRadio() {
  static Frame pending{};
  static bool active=false,waiting=false;
  static uint8_t attempts=0;
  static uint32_t started=0,retryAt=0;
  if(!radioReady) return;
  if(!active) {
    if(xQueueReceive(outgoing,&pending,0)!=pdTRUE) return;
    active=true;waiting=false;attempts=0;retryAt=millis();
  }
  if(waiting) {
    if(!txDone && millis()-started<150) return;
    if(txDone && txSuccess) {active=false;waiting=false;return;}
    waiting=false;
    if(attempts>=3) {Serial.println("# radio delivery failed after retries");active=false;return;}
    retryAt=millis()+40;
  }
  if(static_cast<int32_t>(millis()-retryAt)<0) return;
  addPeer(pending.mac);txDone=false;txSuccess=false;attempts++;started=millis();
  if(esp_now_send(pending.mac,reinterpret_cast<uint8_t*>(pending.data),pending.length)==ESP_OK) waiting=true;
  else if(attempts>=3) {Serial.println("# esp_now_send failed");active=false;}
  else retryAt=millis()+40;
}
}
