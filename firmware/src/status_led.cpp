#include "status_led.h"
#include "config.h"
#include <Arduino.h>

static LedMode      s_mode = LED_FAST;   // start disconnected
static unsigned long s_lastToggle = 0;
static bool          s_on = false;

void statusLedSetup() {
    pinMode(STATUS_LED_PIN, OUTPUT);
    digitalWrite(STATUS_LED_PIN, LOW);
}

void statusLedSet(LedMode mode) { s_mode = mode; }

void statusLedTick() {
    if (s_mode == LED_SOLID) {
        digitalWrite(STATUS_LED_PIN, HIGH);
        return;
    }
    unsigned long interval = (s_mode == LED_SLOW) ? LED_BLINK_SLOW_MS : LED_BLINK_FAST_MS;
    unsigned long now = millis();
    if (now - s_lastToggle >= interval) {
        s_on = !s_on;
        digitalWrite(STATUS_LED_PIN, s_on ? HIGH : LOW);
        s_lastToggle = now;
    }
}
