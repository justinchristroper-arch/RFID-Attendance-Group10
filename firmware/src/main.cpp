#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "hardware.h"

bool connected=false, enrolling=false;
unsigned long lastBeat=0,lastRetry=0;
String host=HOST;
#ifndef DUAL_WIFI
const char *SECOND_SSID="", *SECOND_PASSWORD="";
#endif
const char* networks[]={SSID,SECOND_SSID};
const char* passwords[]={PASSWORD,SECOND_PASSWORD};
int active=-1;
void selectNetwork(int index){
  connected=false;
  active=index;
  WiFi.disconnect();
  WiFi.begin(networks[index],passwords[index]);
  Serial.printf("CampusTap network %d\n",index);
}
void readLaptop(){
  static String line;
  while(Serial.available()){
    char c=Serial.read();
    if(c!='\n'){
      if(line.length()<256) line+=c;
      continue;
    }
    JsonDocument message;
    bool valid=!deserializeJson(message,line);
    line="";
    if(!valid || message["type"]!="campus-host") continue;
    IPAddress address;
    if(!address.fromString(message["ip"] | "")) continue;
    for(int i=0;i<2;i++){
      if(!networks[i][0] || message["ssid"]!=networks[i]) continue;
      if(host!=address.toString() || active!=i){
        host=address.toString();
        connected=false;
        if(active!=i) selectNetwork(i);
        lastRetry=millis();
        lastBeat=millis()-5000;
      }
      Serial.printf("CampusTap link %d %s %s\n",i,WiFi.localIP().toString().c_str(),host.c_str());
    }
  }
}

String sendEvent(String uid){
  if(WiFi.status()!=WL_CONNECTED) return "error";
  HTTPClient http;
  http.setConnectTimeout(1800);
  http.setTimeout(2500);
  if(!http.begin(String("http://")+host+":8765/"+(uid.length()?"tap":"heartbeat"))) return "error";
  http.addHeader("Content-Type","application/json");
  http.addHeader("X-Key",KEY);
  JsonDocument doc;
  doc["device"]="ESP32-10";
  doc["reader"]=readerOK();
  if(uid.length()) doc["uid"]=uid;
  String body;
  serializeJson(doc,body);
  int status=http.POST(body);
  String result="error";
  doc.clear();
  if(status==200 && !deserializeJson(doc,http.getString())) result=doc["result"] | "error";
  http.end();
  return result;
}
void setup(){
  Serial.begin(115200);
#ifdef UNCONFIGURED
  Serial.println("Build check only: wiring unconfirmed");
  while(true) delay(1000);
#endif
  initBoard();
  Serial.printf("RC522 version %02X\n",radio.PCD_ReadRegister(MFRC522::VersionReg));
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);

  selectNetwork(0);
  lastBeat=millis()-5000;
}
void loop(){
  readLaptop();
  unsigned long t=millis();
  if(WiFi.status()!=WL_CONNECTED){
    connected=false;
    if(t-lastRetry>=15000){lastRetry=t; WiFi.reconnect();}
  }
  if(t-lastBeat>=5000){
    lastBeat=t;
    String res=sendEvent("");
    connected=res=="ready" || res=="register";
    enrolling=res=="register";
    Serial.println(res);
    if(!readerOK()) radio.PCD_Init();
  }
  if(!connected||!readerOK()) lights(false,(t/300)%2,!((t/300)%2));
  else lights(false,!enrolling || (t/250)%2,false);
  String uid=readCard();
  if(uid.length()){
    String res=sendEvent(uid);
    Serial.printf("UID %s -> %s\n",uid.c_str(),res.c_str());
    if(res=="error") {connected=false;lastBeat=millis();}
    else {signalResult(res);enrolling=false;}
  }
  delay(30);
}
