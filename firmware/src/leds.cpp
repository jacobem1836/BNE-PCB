#include "leds.h"
#include "config.h"
#include <Arduino.h>
#include <SPI.h>

void ledsSetup() {
    // Pitfall 4: drive LATCH_PIN HIGH before any SPI activity to prevent
    // floating RCLK from latching garbage on power-on.
    pinMode(LATCH_PIN, OUTPUT);
    digitalWrite(LATCH_PIN, HIGH);
    // VSPI default pins: SCLK=18, MISO=19 (unused), MOSI=23, SS=5 (unused)
    // We pass MISO=-1 and SS=-1 because the chain is one-way.
    SPI.begin(18, -1, 23, -1);
    // Clear all registers on boot
    uint8_t zeros[LED_BUF_SIZE] = {0};
    ledsWrite(zeros, LED_BUF_SIZE);
}

void ledsWrite(const uint8_t* buf, size_t len) {
    // SPI_MODE0 + MSBFIRST is mandatory for 74AHCT595 (RESEARCH Pattern 2)
    SPI.beginTransaction(SPISettings(SPI_FREQ_HZ, MSBFIRST, SPI_MODE0));
    digitalWrite(LATCH_PIN, LOW);
    for (size_t i = 0; i < len; i++) {
        SPI.transfer(buf[i]);
    }
    // Pitfall 6: 1µs gap improves latch reliability across long chains
    delayMicroseconds(1);
    digitalWrite(LATCH_PIN, HIGH);
    SPI.endTransaction();
}
