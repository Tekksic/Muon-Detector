volatile uint32_t counts = 0;
volatile unsigned long last_us = 0;

void ISR_pulse() {
  unsigned long now = micros();
  if (now - last_us > 150) {   // 150 µs dead time
    counts++;
    last_us = now;
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(2, INPUT);   // detect external +5V pulse
  attachInterrupt(digitalPinToInterrupt(2), ISR_pulse, RISING);
}

void loop() {
  static unsigned long last_ms = 0;

  if (millis() - last_ms >= 1000) {
    noInterrupts();
    uint32_t c = counts;
    counts = 0;
    interrupts();

    Serial.println(c);   // counts per second
    last_ms += 1000;
  }
}
