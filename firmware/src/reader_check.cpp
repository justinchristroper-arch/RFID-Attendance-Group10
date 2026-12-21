#include <Arduino.h>
#include <SPI.h>
#include <MFRC522.h>

// User's wiring diagram. Only the reader is driven in this build.
MFRC522 radio(5,22);
#include "read_card.h"

#if defined(TEST_LEDS) && !defined(TEST_BUZZER)
constexpr byte pins[] = {4,16,17};
const char *names[] = {"green GPIO4","yellow GPIO16","red GPIO17","off"};
void testLights(){
  static int previous=-1;
  int phase=(millis()/2000)%4;
  if(phase==previous) return;
  for(byte pin:pins) digitalWrite(pin,LOW);
  if(phase<3) digitalWrite(pins[phase],HIGH);
  Serial.printf("LED %s\n",names[phase]);
  previous=phase;
}
#endif

void setup(){
  Serial.begin(115200);
#ifdef TEST_BUZZER
  pinMode(21,OUTPUT);
  digitalWrite(21,LOW);
  pinMode(16,OUTPUT);
  digitalWrite(16,LOW);
#elif defined(TEST_LEDS)
  for(byte pin:pins) pinMode(pin,OUTPUT);
#endif
  SPI.begin(18,19,23,5);
  radio.PCD_Init();
  delay(50);
}

void loop(){
#if defined(TEST_LEDS) && !defined(TEST_BUZZER)
  testLights();
#endif
  static unsigned long last=0;
  static unsigned long count=0;
  byte v=radio.PCD_ReadRegister(MFRC522::VersionReg);
  if(!last || millis()-last>=3000){
    Serial.printf("RC522 VersionReg=0x%02X reads=%lu\n",v,count);
    last=millis();
  }
  if(v!=0 && v!=255){
    String uid=readCard();
    if(uid.length()){
      Serial.printf("Read #%lu UID=%s bytes=%u\n",++count,uid.c_str(),uid.length()/2);
#ifdef TEST_BUZZER
      static unsigned long lastTest=0;
      if(count<=3 && (!lastTest || millis()-lastTest>=4000)){
        lastTest=millis();
        digitalWrite(16,HIGH);
        digitalWrite(21,HIGH);
        delay(1000);
        digitalWrite(21,LOW);
        digitalWrite(16,LOW);
        Serial.println("GPIO21 + yellow GPIO16: 1000 ms complete");
      }
#endif
    }
  }
  delay(40);
}
