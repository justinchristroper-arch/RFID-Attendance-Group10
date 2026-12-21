#pragma once
#include <SPI.h>
#include <MFRC522.h>
#if __has_include("local.h")
#include "local.h"
#else
// Compile check only. Never energize unverified pins.
#define UNCONFIGURED
constexpr int CLK=18, MI=19, MO=23, SS_PIN=5, RESET_PIN=22, GREEN=4,YELLOW=16,RED=17;
const char *SSID="",*PASSWORD="",*HOST="",*KEY="";
#endif
MFRC522 radio(SS_PIN, RESET_PIN);
void lights(bool g,bool y,bool r){
  digitalWrite(GREEN,g);
  digitalWrite(YELLOW,y);
  digitalWrite(RED,r);
}
void initBoard(){
  for(int pin:{GREEN,YELLOW,RED}) {
    pinMode(pin,OUTPUT);
    digitalWrite(pin,LOW);
  }
  SPI.begin(CLK,MI,MO,SS_PIN);
  radio.PCD_Init();
  delay(50);
}
bool readerOK(){
  byte v=radio.PCD_ReadRegister(MFRC522::VersionReg);
  return v!=0 && v!=255;
}
#include "read_card.h"
void signalResult(String result){
  bool ok=result=="accepted", paired=result=="registered";
  if(paired){
    for(int i=0;i<3;i++){
      lights(false,true,false);
      delay(150);
      lights(false,false,false);
      delay(150);
    }
    return;
  }
  lights(ok,false,!ok);
  delay(1000);
}
