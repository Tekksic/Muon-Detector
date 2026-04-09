#include <Servo.h>

Servo servo;

void setup() {
  servo.attach(9);   // PWM pin
}

void loop() {
  // Sweep 0 → 180
  for (int pos = 0; pos <= 180; pos++) {
    servo.write(pos);
    delay(15);  // adjust for speed
  }

  // Sweep 180 → 0
  for (int pos = 180; pos >= 0; pos--) {
    servo.write(pos);
    delay(15);
  }
}
