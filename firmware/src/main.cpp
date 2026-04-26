#include <Arduino.h>
#include "esp_task_wdt.h"
#include "config.h"
#include "net.h"
#include "leds.h"
#include "status_led.h"

static uint8_t       ledBuf[LED_BUF_SIZE] = {0};
static unsigned long lastSuccessMs = 0;
static unsigned long lastFetchMs   = 0;
static bool          everSucceeded = false;

static void wdtSetup() {
    // RESEARCH Pattern 5: arduino-esp32 3.x REQUIRES the struct API.
    // The old esp_task_wdt_init(secs, bool) form will not compile here.
    esp_task_wdt_config_t wdt_cfg = {
        .timeout_ms     = WDT_TIMEOUT_MS,
        .idle_core_mask = 0,
        .trigger_panic  = true
    };
    esp_task_wdt_deinit();
    esp_task_wdt_init(&wdt_cfg);
    esp_task_wdt_add(NULL);
}

void setup() {
    Serial.begin(115200);
    delay(100);
    Serial.println("\n[bne-pcb] boot");

    ledsSetup();         // also clears all 26 registers
    statusLedSetup();
    statusLedSet(LED_FAST);   // disconnected at boot

    wdtSetup();
    netSetup();

    lastSuccessMs = 0;
    lastFetchMs   = 0;
}

void loop() {
    esp_task_wdt_reset();      // Feed every iteration (Pitfall 2)

    netLoopReconnect();        // FIRM-03

    unsigned long now = millis();

    // FIRM-01: poll every POLL_INTERVAL_MS when connected
    if (netIsConnected() && (now - lastFetchMs) >= POLL_INTERVAL_MS) {
        lastFetchMs = now;
        uint8_t newBuf[LED_BUF_SIZE];
        if (netFetchLeds(newBuf, LED_BUF_SIZE)) {
            memcpy(ledBuf, newBuf, LED_BUF_SIZE);
            lastSuccessMs = now;
            everSucceeded = true;
            statusLedSet(LED_SOLID);
            ledsWrite(ledBuf, LED_BUF_SIZE);
            Serial.println("[bne-pcb] fetch ok");
        } else {
            // FIRM-04: clear after CLEAR_TIMEOUT_MS of no success
            // FIRM-06: retain ledBuf if within timeout
            if (everSucceeded && (now - lastSuccessMs) > CLEAR_TIMEOUT_MS) {
                memset(ledBuf, 0, LED_BUF_SIZE);
                statusLedSet(LED_SLOW);   // connected but no data
                ledsWrite(ledBuf, LED_BUF_SIZE);
                Serial.println("[bne-pcb] cleared after 90s no data");
            } else if (!everSucceeded && (now - lastSuccessMs) > CLEAR_TIMEOUT_MS) {
                // Boot case: never succeeded, treat 90s as "no data" too
                statusLedSet(LED_SLOW);
            }
            Serial.println("[bne-pcb] fetch failed");
        }
    }

    // FIRM-05: status LED reflects current state
    if (!netIsConnected()) {
        statusLedSet(LED_FAST);
    }
    statusLedTick();

    delay(10);   // brief yield — WDT fed at top of loop
}
