# Phase 2: ESP32 Firmware - Research

**Researched:** 2026-04-26
**Domain:** ESP32 Arduino C++ — PlatformIO, SPI shift registers, WiFi resilience, WDT
**Confidence:** HIGH (core stack verified via official docs and community sources)

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- PlatformIO (VS Code extension) as build system — git-friendly, library management
- Arduino framework on ESP32 — WiFi.h, HTTPClient.h, SPI.h
- `firmware/` subdirectory at repo root with `platformio.ini`
- `firmware/src/config.h` (gitignored) + `config.h.example` checked in
- Hardware SPI (VSPI, MOSI=23, SCLK=18)
- MSB-first bit ordering within each byte — matches Phase 1 API
- Dedicated GPIO for latch (RCLK), toggled after full 26-byte SPI transfer
- Clear all LEDs (26 zero bytes) after 90s with no successful HTTP response (FIRM-04)
- Retain last state during transient failures <90s (FIRM-06)
- Status LED: solid = connected+data; slow blink 1s = connected+no data; fast blink 250ms = disconnected
- WiFi reconnect: `WiFi.begin()` retry loop every 5s (FIRM-03)
- Hardware WDT at 30s

### Claude's Discretion
- Specific GPIO pin for latch and status LED
- platformio.ini board target and framework version
- Task structure (single-core loop vs FreeRTOS tasks)
- HTTP timeout value
- config.h.example template format

### Deferred Ideas (OUT OF SCOPE)
- OTA firmware updates (FIRM-07)
- Multiple SSID fallback
- WiFiManager AP provisioning
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FIRM-01 | ESP32 fetches LED state via HTTP GET /leds every 30s | HTTPClient + millis() 30s interval pattern |
| FIRM-02 | ESP32 decodes 26-byte bitmask and shifts out via hardware SPI to daisy-chained shift registers | SPIClass VSPI, SPI_MODE0, MSBFIRST, latch GPIO toggle |
| FIRM-03 | ESP32 auto-reconnects WiFi on connection loss without power cycle | WiFiEvent callback + WiFi.begin() retry loop |
| FIRM-04 | ESP32 clears all LEDs if no successful HTTP response for >90s | lastSuccessMs timestamp, 90s timeout, write 26 zero bytes |
| FIRM-05 | Single WiFi status LED indicates connected / disconnected / no data | millis()-based non-blocking blink at 1s / 250ms |
| FIRM-06 | ESP32 retains last known LED state during transient HTTP failure | Do not overwrite ledBuf on HTTP error |
</phase_requirements>

---

## Summary

Phase 2 is greenfield ESP32 C++ firmware built with PlatformIO and the Arduino framework. The core loop is straightforward: every 30 seconds, fetch 26 bytes from the cloud API, write them to 26 daisy-chained 74AHCT595 shift registers via hardware SPI, and manage a status LED. The main complexity areas are the PlatformIO toolchain setup (specifically the platform version — the official PlatformIO espressif32 platform stalled at arduino-esp32 2.x; arduino-esp32 3.x requires the community pioarduino fork), the WDT API breaking change in arduino-esp32 3.x, and correct WiFi reconnect handling.

All core libraries (WiFi.h, HTTPClient.h, SPI.h) are bundled with the Arduino framework — no `lib_deps` entries needed. SPI for 74HC595/74AHCT595 uses SPI_MODE0 (CPOL=0, CPHA=0), MSB-first, latch low-before/high-after pattern. A single blocking loop is sufficient — no FreeRTOS required. Non-blocking status LED blink uses millis() comparison, following the standard Arduino blink-without-delay pattern.

**Primary recommendation:** Use pioarduino community platform (arduino-esp32 3.x) from day one to avoid migrating the WDT API later. Structure the loop as: check WiFi → fetch → update LEDs → update status LED → feed WDT → delay remainder of 30s interval.

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| arduino-esp32 | 3.3.8 (via pioarduino) | ESP32 Arduino core — WiFi, SPI, HTTPClient | Community-maintained, latest ESP-IDF 5.5.x |
| WiFi.h | bundled | WiFi STA mode, reconnect, events | Official Arduino-ESP32 library |
| HTTPClient.h | bundled | HTTP GET, timeout, response reading | Official Arduino-ESP32 library |
| SPI.h | bundled | Hardware SPI transfers | Official Arduino-ESP32 library |
| esp_task_wdt.h | bundled (ESP-IDF) | Hardware watchdog timer | Part of ESP-IDF, included in arduino-esp32 |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| JLed | ~6.x (optional) | Non-blocking LED patterns | Only if millis() blink logic gets complex; not required |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pioarduino fork | official platformio/espressif32 | Official stalled at arduino-esp32 2.x — misses WDT struct API, newer WiFi fixes |
| single-core loop | FreeRTOS tasks | FreeRTOS adds complexity for no benefit at 30s polling rate |
| millis() LED blink | JLed library | Library is overkill for 3 LED states; millis() is zero-dependency |

**Installation (platformio.ini platform line):**
```ini
platform = https://github.com/pioarduino/platform-espressif32/releases/download/stable/platform-espressif32.zip
```
No `lib_deps` needed — WiFi, HTTPClient, SPI are all bundled with the framework. [VERIFIED: community.platformio.org + pioarduino docs]

**Version verification:**
- pioarduino latest stable: 55.03.38-1 (april 2025), bundles arduino-esp32 3.3.8 / ESP-IDF 5.5.4 [VERIFIED: github.com/pioarduino/platform-espressif32/releases]

---

## Architecture Patterns

### Recommended Project Structure
```
firmware/
├── platformio.ini          # build config — platform, board, framework, monitor_speed
├── src/
│   ├── main.cpp            # setup() + loop() — orchestration only
│   ├── config.h            # GITIGNORED — WiFi creds, API_URL, pin defs
│   └── config.h.example    # checked in — placeholder values only
└── .gitignore              # ignore src/config.h
```

### Pattern 1: platformio.ini for ESP32 Arduino (pioarduino)
**What:** Minimal working configuration targeting standard ESP32 devkit
**When to use:** All ESP32 Arduino projects on current arduino-esp32 3.x

```ini
; Source: docs.platformio.org + pioarduino community
[env:esp32dev]
platform = https://github.com/pioarduino/platform-espressif32/releases/download/stable/platform-espressif32.zip
board = esp32dev
framework = arduino
monitor_speed = 115200
upload_speed = 921600
```

No `lib_deps` required — WiFi, HTTPClient, SPI are all bundled with the arduino framework. [VERIFIED: community.platformio.org/t/arduinoiotcloud-and-httpclient-esp32]

### Pattern 2: Hardware SPI to 74AHCT595 (single-register pattern, extend to 26)
**What:** SPIClass VSPI + SPI_MODE0 + latch GPIO — correct mode for 74HC595/74AHCT595
**When to use:** Any 74HC595/74AHCT595 chain via hardware SPI

```cpp
// Source: forum.arduino.cc/t/esp32-a-simple-way-to-use-spi-hardware-for-simple-devices-like-74hc595
#include <SPI.h>

const uint8_t LATCH_PIN = 5;   // Claude's discretion — pick unused GPIO
const uint32_t SPI_FREQ  = 1000000; // 1 MHz — conservative, reliable across 26-register chain

void setup() {
    SPI.begin(18, -1, 23, -1);   // SCLK=18, MISO=unused, MOSI=23, SS=unused
    pinMode(LATCH_PIN, OUTPUT);
    digitalWrite(LATCH_PIN, HIGH);
}

// Write 26 bytes atomically — all 208 LEDs update at latch rising edge
void writeLeds(uint8_t* buf, size_t len) {
    SPI.beginTransaction(SPISettings(SPI_FREQ, MSBFIRST, SPI_MODE0));
    digitalWrite(LATCH_PIN, LOW);
    for (size_t i = 0; i < len; i++) {
        SPI.transfer(buf[i]);
    }
    digitalWrite(LATCH_PIN, HIGH);
    SPI.endTransaction();
}
```

**Why SPI_MODE0:** 74AHCT595 clocks data on rising edge of SRCLK (clock idles low = CPOL=0, capture on leading/rising edge = CPHA=0 → MODE0). [CITED: docs.espressif.com/projects/arduino-esp32/en/latest/api/spi.html]

**Why 1 MHz:** Conservative but sufficient. The 74AHCT595 is rated to 83 MHz at 5V, but PCB trace quality and daisy-chain signal integrity across 26 chips makes 1–8 MHz the safe range for v1. [ASSUMED — see Assumptions Log A1]

### Pattern 3: HTTP GET binary response (26 bytes)
**What:** HTTPClient + WiFiClient, read exactly N bytes from stream
**When to use:** Plain HTTP (not HTTPS) to Fly.io endpoint

```cpp
// Source: avantmaker.com ESP32 HTTPClient reference + espressif/arduino-esp32 source
#include <HTTPClient.h>
#include <WiFi.h>

bool fetchLeds(uint8_t* buf, size_t expectedLen) {
    WiFiClient client;
    HTTPClient http;
    http.setConnectTimeout(5000);  // TCP handshake timeout ms
    http.setTimeout(10000);        // response read timeout ms
    if (!http.begin(client, API_URL)) return false;

    int code = http.GET();
    if (code != 200) {
        http.end();
        return false;
    }

    // Read exactly 26 bytes from stream
    WiFiClient* stream = http.getStreamPtr();
    size_t bytesRead = stream->readBytes(buf, expectedLen);
    http.end();
    return bytesRead == expectedLen;
}
```

**Key:** Use `http.getStreamPtr()->readBytes()` not `http.getString()` for binary data. getString() allocates a String object and is unreliable for non-text payloads. [CITED: avantmaker.com/references/esp32-arduino-core-index/esp32-httpclient-library]

**HTTPS note:** Fly.io serves HTTPS. For plain HTTP polling, either: (a) use the HTTP-redirect URL if Fly.io allows it, or (b) use WiFiClientSecure with `setInsecure()` for a personal device. See Open Questions. [ASSUMED — see A2]

### Pattern 4: WiFi reconnect (event callback + fallback polling)
**What:** WiFiEvent DISCONNECTED callback triggers reconnect attempt; loop() polls status as safety net
**When to use:** ESP32 WiFi STA mode, production reconnect

```cpp
// Source: docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html
#include <WiFi.h>

volatile bool wifiConnected = false;

void onWifiEvent(WiFiEvent_t event) {
    switch (event) {
        case ARDUINO_EVENT_WIFI_STA_GOT_IP:
            wifiConnected = true;
            break;
        case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
            wifiConnected = false;
            // Do NOT call WiFi.begin() here — callbacks run on FreeRTOS WiFi task
            // Signal main loop to reconnect instead
            break;
    }
}

void setup() {
    WiFi.onEvent(onWifiEvent);
    WiFi.setAutoReconnect(false);  // Manage manually for explicit 5s retry
    WiFi.begin(WIFI_SSID, WIFI_PASS);
}

void tryReconnect() {
    if (!wifiConnected && WiFi.status() != WL_CONNECTED) {
        WiFi.disconnect(true);
        delay(100);
        WiFi.begin(WIFI_SSID, WIFI_PASS);
    }
}
```

**Key pitfall:** Never call `WiFi.begin()` inside a WiFiEvent callback — callbacks run on the WiFi FreeRTOS task and calling networking APIs there causes hangs. Set a flag; act in loop(). [CITED: docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html]

### Pattern 5: Hardware WDT (arduino-esp32 3.x API)
**What:** Task WDT using esp_task_wdt_config_t struct — required for arduino-esp32 3.x
**When to use:** arduino-esp32 3.x (pioarduino 55.x)

```cpp
// Source: iotassistant.io/esp32/fixing-error-hardware-wdt-arduino-esp32
#include "esp_task_wdt.h"

#define WDT_TIMEOUT_MS 30000  // 30 seconds

void setup() {
    esp_task_wdt_config_t wdt_cfg = {
        .timeout_ms      = WDT_TIMEOUT_MS,
        .idle_core_mask  = 0,   // Don't watch idle tasks
        .trigger_panic   = true
    };
    esp_task_wdt_deinit();         // Reset any default WDT config first
    esp_task_wdt_init(&wdt_cfg);   // 3.x struct-based API
    esp_task_wdt_add(NULL);        // Subscribe current task (loopTask)
}

void loop() {
    // ... do work ...
    esp_task_wdt_reset();          // Reset WDT at top of each loop iteration
}
```

**Breaking change:** arduino-esp32 2.x used `esp_task_wdt_init(seconds, bool)`. 3.x requires the struct. The old two-argument form will not compile on 3.x. [VERIFIED: esp32.com/viewtopic.php?t=40261 + iotassistant.io fix article]

### Pattern 6: Non-blocking status LED
**What:** millis() comparison driving LED state from connection/data enum
**When to use:** Any status LED with multiple blink patterns

```cpp
// Source: mechatronicslab.net + esp32io.com blink-without-delay tutorials
enum LedState { LED_SOLID, LED_SLOW, LED_FAST };
LedState ledState = LED_FAST;  // start disconnected

unsigned long lastLedToggle = 0;
bool ledOn = false;

void updateStatusLed() {
    uint32_t now = millis();
    uint32_t interval = 0;
    switch (ledState) {
        case LED_SOLID: digitalWrite(STATUS_LED_PIN, HIGH); return;
        case LED_SLOW:  interval = 1000; break;  // 1s blink
        case LED_FAST:  interval = 250;  break;  // 250ms blink
    }
    if (now - lastLedToggle >= interval) {
        ledOn = !ledOn;
        digitalWrite(STATUS_LED_PIN, ledOn ? HIGH : LOW);
        lastLedToggle = now;
    }
}
```

### Pattern 7: 90s degradation timer + last-known-state
**What:** Track lastSuccessMs; clear LEDs only after 90s elapsed with no HTTP 200
**When to use:** FIRM-04 + FIRM-06

```cpp
unsigned long lastSuccessMs = 0;
uint8_t ledBuf[26] = {0};
const uint32_t CLEAR_TIMEOUT_MS = 90000;

// In fetch loop:
if (fetchLeds(newBuf, 26)) {
    memcpy(ledBuf, newBuf, 26);
    lastSuccessMs = millis();
    ledState = LED_SOLID;
} else {
    if (millis() - lastSuccessMs > CLEAR_TIMEOUT_MS) {
        memset(ledBuf, 0, 26);  // Clear after 90s
        ledState = LED_SLOW;    // connected but no data
    }
    // else: retain ledBuf as-is (FIRM-06)
}
writeLeds(ledBuf, 26);
```

### Anti-Patterns to Avoid
- **WiFi.begin() in WiFiEvent callback:** Causes WiFi stack deadlock — always set a flag and act in loop() [VERIFIED: official docs]
- **getString() for binary payloads:** Allocates String, truncates at null bytes — use getStreamPtr()->readBytes() [VERIFIED: arduino-esp32 source]
- **delay(30000) as poll interval:** Blocks WDT feed and status LED — use millis()-based interval [ASSUMED: A3]
- **esp_task_wdt_init(30, true) on 3.x:** Old 2-arg API, compile error on 3.x — use struct API [VERIFIED: esp32 forum]
- **WiFi.setAutoReconnect(true) alone:** Auto-reconnect has known reliability issues in certain disconnect scenarios — supplement with explicit retry loop [CITED: github.com/espressif/arduino-esp32/issues/7210]

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SPI protocol timing | Bit-bang MOSI/SCLK manually | SPI.h hardware SPI | CPU-free, correct timing, handles 26 bytes at 1 MHz in <250µs |
| Watchdog timer | Manual reset loop | esp_task_wdt (ESP-IDF) | Hardware-backed, survives network stack hangs |
| LED blink timing | Nested delays | millis() comparison | Delay blocks WDT reset and status updates |
| WiFi credential storage | Hardcoded in source | config.h + .gitignore | Keeps secrets out of git |

**Key insight:** 74AHCT595 is not truly SPI (no MISO, CS is replaced by a separate RCLK latch), but hardware SPI works perfectly as a one-way bitstream with manual latch GPIO — do not build a custom bit-bang driver.

---

## Common Pitfalls

### Pitfall 1: HTTPS on Fly.io without certificate validation
**What goes wrong:** `http.begin(client, API_URL)` with plain `WiFiClient` silently fails or returns error on an HTTPS URL
**Why it happens:** Plain WiFiClient does not do TLS. Fly.io redirects HTTP→HTTPS or only serves HTTPS
**How to avoid:** Use `WiFiClientSecure` with `setInsecure()` for personal device (acceptable for v1). Or configure Fly.io to serve HTTP on internal port but expose HTTPS — the ESP32 hits HTTPS regardless. [ASSUMED — see A2]
**Warning signs:** HTTP error code -1 or -11 (HTTPC_ERROR_CONNECTION_REFUSED / HTTPC_ERROR_READ_TIMEOUT) on first fetch attempt

### Pitfall 2: WDT triggers during WiFi reconnect
**What goes wrong:** WiFi.begin() retry loop with `delay(5000)` triggers the 30s WDT if multiple retries are needed
**Why it happens:** delay() blocks the task; WDT timer runs; if reconnect takes >30s total, panic/reboot
**How to avoid:** Feed WDT inside the reconnect wait: replace `delay(5000)` with a millis()-based loop that calls `esp_task_wdt_reset()` every iteration
**Warning signs:** Unexpected reboots (WDT panic) during WiFi outages

### Pitfall 3: Official platformio/espressif32 platform + 3.x WDT
**What goes wrong:** platformio/espressif32 (official) bundles arduino-esp32 2.x; the WDT struct API and newer WiFi fixes are absent
**Why it happens:** Official platform development stalled at 2.x
**How to avoid:** Use pioarduino fork from day one. Confirm `platform = https://github.com/pioarduino/platform-espressif32/releases/download/stable/platform-espressif32.zip`
**Warning signs:** Compile errors on esp_task_wdt_config_t; missing WiFi event constants

### Pitfall 4: Latch GPIO floating at startup
**What goes wrong:** All 26 shift registers latch garbage data before first SPI write completes
**Why it happens:** RCLK/latch GPIO defaults to floating on ESP32 boot; shift registers latch random content
**How to avoid:** `pinMode(LATCH_PIN, OUTPUT); digitalWrite(LATCH_PIN, HIGH);` in setup() before first write, then immediately write 26 zero bytes to clear
**Warning signs:** Random LEDs lit on power-on that clear after first poll

### Pitfall 5: WiFiEvent callback safety
**What goes wrong:** Calling WiFi.begin(), WiFi.disconnect(), or Serial.print() inside the DISCONNECTED callback hangs the WiFi stack
**Why it happens:** Callbacks execute on the WiFi FreeRTOS task — re-entering WiFi APIs from that context is not safe
**How to avoid:** Set a plain `volatile bool` flag in the callback; check and act in loop()
**Warning signs:** Firmware hangs on disconnect with no serial output; WDT fires shortly after

### Pitfall 6: SPI latch pulse width
**What goes wrong:** Latch pulse too short — 74AHCT595 doesn't register it, registers don't update
**Why it happens:** At fast GPIO toggle speeds, the RCLK pulse may be shorter than the 74AHCT595 minimum setup time (typically ~5ns, but PCB parasitics matter)
**How to avoid:** `digitalWrite(HIGH)` followed by `digitalWrite(LOW)` with no delay is fine for most cases; if latch is unreliable, add a single `delayMicroseconds(1)` between
**Warning signs:** First byte of each burst is correct but some bytes are shifted by one register

---

## Code Examples

### Full main.cpp sketch outline
```cpp
// Source: research synthesis — all patterns above
#include <WiFi.h>
#include <HTTPClient.h>
#include <SPI.h>
#include "esp_task_wdt.h"
#include "config.h"   // WIFI_SSID, WIFI_PASS, API_URL, LATCH_PIN, STATUS_LED_PIN

static uint8_t ledBuf[26]  = {0};
static unsigned long lastSuccessMs  = 0;
static unsigned long lastFetchMs    = 0;
static unsigned long lastReconnectMs = 0;
static volatile bool wifiConnected  = false;

enum LedState { LED_SOLID, LED_SLOW, LED_FAST } ledState = LED_FAST;

// WiFiEvent, fetchLeds(), writeLeds(), updateStatusLed() — see patterns above

void setup() {
    Serial.begin(115200);
    pinMode(LATCH_PIN, OUTPUT);
    digitalWrite(LATCH_PIN, HIGH);
    SPI.begin(18, -1, 23, -1);
    writeLeds(ledBuf, 26);  // clear on boot

    esp_task_wdt_config_t wdt_cfg = {
        .timeout_ms = 30000, .idle_core_mask = 0, .trigger_panic = true
    };
    esp_task_wdt_deinit();
    esp_task_wdt_init(&wdt_cfg);
    esp_task_wdt_add(NULL);

    WiFi.onEvent(onWifiEvent);
    WiFi.setAutoReconnect(false);
    WiFi.begin(WIFI_SSID, WIFI_PASS);
}

void loop() {
    esp_task_wdt_reset();

    // WiFi reconnect every 5s when disconnected
    if (!wifiConnected && millis() - lastReconnectMs > 5000) {
        WiFi.disconnect(true);
        WiFi.begin(WIFI_SSID, WIFI_PASS);
        lastReconnectMs = millis();
    }

    // Fetch every 30s when connected
    if (wifiConnected && millis() - lastFetchMs > 30000) {
        lastFetchMs = millis();
        uint8_t newBuf[26];
        if (fetchLeds(newBuf, 26)) {
            memcpy(ledBuf, newBuf, 26);
            lastSuccessMs = millis();
            ledState = LED_SOLID;
        } else {
            if (millis() - lastSuccessMs > 90000) {
                memset(ledBuf, 0, 26);
                ledState = LED_SLOW;
            }
            // else retain ledBuf (FIRM-06)
        }
        writeLeds(ledBuf, 26);
    }

    if (!wifiConnected) ledState = LED_FAST;
    updateStatusLed();
}
```

### config.h.example
```cpp
// Copy to config.h and fill in real values. DO NOT commit config.h.
#pragma once

#define WIFI_SSID       "your-ssid"
#define WIFI_PASS       "your-password"
#define API_URL         "https://your-fly-app.fly.dev/leds"

#define LATCH_PIN       5    // GPIO for 74AHCT595 RCLK
#define STATUS_LED_PIN  2    // GPIO for status LED (GPIO2 = onboard LED on most ESP32 devkits)
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `esp_task_wdt_init(secs, bool)` | `esp_task_wdt_init(&config_struct)` | arduino-esp32 3.0.0 | Must use struct API with pioarduino 55.x |
| `platformio/espressif32` (official) | `pioarduino/platform-espressif32` (community) | 2023/2024 | Official stalled at arduino-esp32 2.x |
| `WiFi.setAutoReconnect(true)` alone | Event callback + explicit retry loop | Ongoing known issue | More reliable in practice |

**Deprecated/outdated:**
- `esp_task_wdt_init(seconds, bool)`: Old 2-arg API, removed in arduino-esp32 3.x
- `platformio/espressif32` official: Frozen at 2.x — do not use for new projects wanting 3.x

---

## Runtime State Inventory

> Not applicable — this is a greenfield firmware phase (no existing firmware, no stored state, no rename/refactor).

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| PlatformIO CLI (`pio`) | Build, flash, monitor | ✗ | — | Install via `pip install platformio` or VS Code extension |
| Python 3 | PlatformIO | ✓ | 3.14.3 | — |
| pip | PlatformIO install | ✓ | (system pip) | — |
| USB serial (CP2102/CH340) | Flash ESP32 | Unknown — hardware dependent | — | Must have USB-serial adapter on devkit |
| ESP32 devkit hardware | Testing FIRM-02 | Unknown | — | Cannot test SPI output without hardware |
| Breadboard + 74AHCT595 x1+ | Shift register test | Unknown | — | Can smoke-test with 1 register before 26 |

**Missing dependencies with no fallback:**
- Physical ESP32 devkit hardware required for any firmware testing — there is no emulator for this stack
- At least 1x 74AHCT595 + LEDs on breadboard required to verify FIRM-02

**Missing dependencies with fallback:**
- PlatformIO not installed (`pio` not found) — install step must be first task in Wave 0: `pip install platformio` or VS Code PlatformIO extension

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | 1 MHz SPI clock is safe for 26 daisy-chained 74AHCT595 on prototype PCB | Standard Stack, Pattern 2 | LEDs may be unreliable at higher speeds — but 1 MHz is conservative so risk is low |
| A2 | Fly.io endpoint requires HTTPS (not plain HTTP); WiFiClientSecure + setInsecure() is the correct client class | Pattern 3, Pitfall 1 | If HTTP is available, plain WiFiClient works and is simpler |
| A3 | Using millis()-based 30s interval (not delay(30000)) is necessary to keep WDT fed | Anti-Patterns | If loop() is otherwise fast, delay(30000) alone would trigger 30s WDT — millis is safer regardless |

---

## Open Questions

1. **HTTPS vs HTTP for Fly.io endpoint**
   - What we know: Fly.io by default serves HTTPS; Phase 1 `fly.toml` deployed a Flask app
   - What's unclear: Whether the deployed app accepts plain HTTP on port 80 or only HTTPS on 443
   - Recommendation: Assume HTTPS. Use `WiFiClientSecure` with `client.setInsecure()` for v1 (personal device, no CA pinning needed). Revisit for v2 if security matters.

2. **Specific latch GPIO and status LED GPIO**
   - What we know: Claude's discretion per CONTEXT.md; MOSI=23, SCLK=18 are locked
   - What's unclear: Final pin assignment depends on physical ESP32 devkit variant and available GPIOs
   - Recommendation: Default latch=GPIO5, status LED=GPIO2 (onboard LED on most ESP32 devkits) in config.h.example — user overrides if needed.

3. **SPI clock frequency tuning**
   - What we know: 74AHCT595 rated to 83 MHz; 1 MHz used in community examples
   - What's unclear: Whether 8 MHz is reliable across 26 chained registers on prototype PCB traces
   - Recommendation: Start at 1 MHz. After breadboard test passes, trial 4 MHz. Leave tunable via config.h constant.

---

## Sources

### Primary (HIGH confidence)
- [docs.espressif.com — Arduino-ESP32 WiFi API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html) — WiFiEvent callback, setAutoReconnect
- [docs.espressif.com — Arduino-ESP32 SPI API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/spi.html) — SPIClass VSPI, SPI_MODE0, beginTransaction
- [docs.platformio.org — Espressif 32 platform](https://docs.platformio.org/en/latest/platforms/espressif32.html) — platformio.ini structure
- [github.com/pioarduino/platform-espressif32/releases](https://github.com/pioarduino/platform-espressif32/releases) — Latest stable release 55.03.38-1 / arduino-esp32 3.3.8

### Secondary (MEDIUM confidence)
- [iotassistant.io — Fixing WDT errors arduino-esp32 3.x](https://iotassistant.io/esp32/fixing-error-hardware-wdt-arduino-esp32/) — esp_task_wdt_config_t struct API with code example
- [forum.arduino.cc — SPI hardware for 74HC595](https://forum.arduino.cc/t/esp32-a-simple-way-to-use-spi-hardware-for-simple-devices-like-74hc595/695783) — SPI_MODE0 + latch GPIO pattern, 8 MHz tested
- [avantmaker.com — ESP32 HTTPClient getStream](https://avantmaker.com/references/esp32-arduino-core-index/esp32-httpclient-library/esp32-httpclient-library-getstream/) — getStreamPtr + readBytes for binary
- [community.platformio.org — arduino-esp32 3.x in PlatformIO](https://community.platformio.org/t/use-of-arduino-esp32-in-platformio/45382) — pioarduino fork recommended

### Tertiary (LOW confidence)
- [github.com/espressif/arduino-esp32/issues/7210](https://github.com/espressif/arduino-esp32/issues/7210) — WiFi.setAutoReconnect() reliability issues (open issue, unresolved)
- [esp32.com/viewtopic.php?t=40261](https://esp32.com/viewtopic.php?t=40261) — WDT 3.0.x breaking change forum thread

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — pioarduino version verified via releases page; WiFi/SPI/HTTPClient verified as bundled
- Architecture: HIGH — SPI_MODE0 for 74HC595 verified via official SPI docs and community examples; WDT struct API verified
- Pitfalls: HIGH — WiFiEvent callback safety from official docs; WDT API change verified; HTTPS assumption flagged as A2
- GPIO pins: LOW — Claude's discretion; depends on physical devkit variant

**Research date:** 2026-04-26
**Valid until:** 2026-10-26 (stable platform; pioarduino release cadence is roughly quarterly)
