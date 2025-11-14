int relayPin = A0;     // Relay pin
int buzzerPin = 3;     // PWM-capable pin for buzzer

void setup() {
  Serial.begin(115200);
  pinMode(relayPin, OUTPUT);
  pinMode(buzzerPin, OUTPUT);

  digitalWrite(relayPin, HIGH);   // Relay OFF initially
  digitalWrite(buzzerPin, LOW);   // Buzzer OFF initially
}

void loop() {

  if (Serial.available()) {
    char cmd = Serial.read();

    if (cmd == '1') {
      // TURN ON RELAY
      digitalWrite(relayPin, LOW);  // LOW = ON
      Serial.println("RELAY ON");

      // PLAY BUZZER FOR 1 SECOND USING PWM
      tone(buzzerPin, 1000);  // 1 kHz tone
      delay(1000);             // duration 1 sec
      noTone(buzzerPin);       // stop buzzer
    }

    else if (cmd == '2') {
      // TURN OFF RELAY
      digitalWrite(relayPin, HIGH); // HIGH = OFF
      Serial.println("RELAY OFF");

      noTone(buzzerPin);           // make sure buzzer is off
    }
  }
}
