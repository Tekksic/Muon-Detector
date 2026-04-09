#include <Servo.h>

Servo servo;

const int PIN_A = A0;
const int PIN_B = A1;
const int THRESHOLD = 600;
const unsigned long DEBOUNCE_US = 150;
const unsigned long COINCIDENCE_US = 500;
const unsigned long PLOT_INTERVAL_MS = 50;  // 20 Hz plot rate — smooth but not overwhelming

volatile uint32_t countsA = 0;
volatile uint32_t countsB = 0;
volatile uint32_t countsCoinc = 0;

bool prevA = false;
bool prevB = false;
unsigned long lastA_us = 0;
unsigned long lastB_us = 0;

// Peak tracking between plot updates
int peakA = 0;
int peakB = 0;

void setup() {
  Serial.begin(115200);
  servo.attach(9);
}

void loop() {
  // --- Motor command parser ---
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd.length() > 1 && cmd.charAt(0) == 'M') {
      int angle = cmd.substring(1).toInt();
      angle = constrain(angle, 0, 180);
      servo.write(angle);
    }
  }

  // --- Analog reads ---
  unsigned long now = micros();

  int valA = analogRead(PIN_A);
  int valB = analogRead(PIN_B);

  valB = valB*1;

  // Track peaks between plot updates
  if (valA > peakA) peakA = valA;
  if (valB > peakB) peakB = valB;

  // --- Pulse detection ---
  bool hitA = valA >= THRESHOLD;
  bool hitB = valB >= THRESHOLD;

  if (hitA && !prevA && (now - lastA_us > DEBOUNCE_US)) {
    countsA++;
    lastA_us = now;
    if (now - lastB_us <= COINCIDENCE_US) {
      countsCoinc++;
    }
  }

  if (hitB && !prevB && (now - lastB_us > DEBOUNCE_US)) {
    countsB++;
    lastB_us = now;
    if (now - lastA_us <= COINCIDENCE_US) {
      countsCoinc++;
    }
  }

  prevA = hitA;
  prevB = hitB;

  // --- Plotter output at fixed rate ---
  static unsigned long lastPlot_ms = 0;
  if (millis() - lastPlot_ms >= PLOT_INTERVAL_MS) {
    Serial.print("PeakA:");
    Serial.print(peakA);
    Serial.print("\tPeakB:");
    Serial.print(peakB);
    Serial.print("\tNowA:");
    Serial.print(valA);
    Serial.print("\tNowB:");
    Serial.print(valB);
    Serial.print("\tThresh:");
    Serial.println(THRESHOLD);

    peakA = 0;
    peakB = 0;
    lastPlot_ms = millis();
  }

  // --- Count reporter (every 1000 ms) ---
  static unsigned long last_ms = 0;
  if (millis() - last_ms >= 1000) {
    noInterrupts();
    uint32_t a = countsA;
    uint32_t b = countsB;
    uint32_t c = countsCoinc;
    countsA = 0;
    countsB = 0;
    countsCoinc = 0;
    interrupts();

    Serial.print("D\t");
    Serial.print(a);
    Serial.print("\t");
    Serial.print(b);
    Serial.print("\t");
    Serial.println(c);

    last_ms += 1000;
  }
}