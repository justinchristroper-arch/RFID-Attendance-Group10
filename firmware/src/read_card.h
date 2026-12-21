#pragma once
String readCard(){
  if(!radio.PICC_IsNewCardPresent() || !radio.PICC_ReadCardSerial()) return "";
  String uid;
  for(byte i=0;i<radio.uid.size;i++){
    char hex[3];
    snprintf(hex,sizeof hex,"%02X",radio.uid.uidByte[i]);
    uid+=hex;
  }
  radio.PICC_HaltA();
  radio.PCD_StopCrypto1();
  return uid;
}
