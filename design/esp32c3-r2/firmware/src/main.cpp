#include <Arduino.h>
#include "protocol.h"

constexpr int led = 3;
static LineReader reader;
void setup() {
  pinMode(led, OUTPUT);
  digitalWrite(led, LOW);
  Serial.begin(115200, SERIAL_8N1, 20, 21);
  Serial.println("AIPCB C3 R2 READY");
}
void loop() {
  while (Serial.available()) {
    const char *reply = reader.feed(Serial.read());
    if (!reply) continue;
    digitalWrite(led, reader.lit ? HIGH : LOW);
    Serial.println(reply);
  }
  delay(1);
}
