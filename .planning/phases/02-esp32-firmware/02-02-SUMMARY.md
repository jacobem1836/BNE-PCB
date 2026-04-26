---
phase: 02-esp32-firmware
plan: 02
subsystem: firmware
tags: [esp32, arduino, spi, wifi, https, wdt]
dependency_graph:
  requires: [02-01]
  provides: [flashable-firmware-binary, all-FIRM-requirements]
  affects: [firmware/src/]
tech_stack:
  added: [WiFiClientSecure, HTTPClient, SPI, esp_task_wdt]
  patterns: [event-driven-wifi-reconnect, non-blocking-blink-state-machine, binary-safe-https-fetch]
key_files:
  created:
    - firmware/src/leds.h
    - firmware/src/leds.cpp
    - firmware/src/net.h
    - firmware/src/net.cpp
    - firmware/src/status_led.h
    - firmware/src/status_led.cpp
  modified:
    - firmware/src/main.cpp
decisions:
  - "WiFi.setAutoReconnect(false) — explicit reconnect loop gives WDT control and avoids callback reentrancy"
  - "setInsecure() on WiFiClientSecure — v1 approach for personal device, no CA pinning required"
  - "getStreamPtr()->readBytes() instead of getString() — getString() truncates on null bytes in binary payloads"
  - "LATCH_PIN driven HIGH in ledsSetup() before SPI.begin() — prevents floating RCLK latching garbage on power-on"
  - "esp_task_wdt_config_t struct API — mandatory for arduino-esp32 3.x; 2-arg form removed"
metrics:
  duration: "~15 minutes"
  completed: "2026-04-26"
  tasks_completed: 3
  files_created: 6
  files_modified: 1
---

# Phase 02 Plan 02: ESP32 Firmware Implementation Summary

Full ESP32 firmware implementing WiFi STA with event-driven reconnect, HTTPS binary fetch from Fly.io, 26-byte VSPI shift-out to 74AHCT595 chain, hardware WDT, 90s clear-on-stale, and non-blocking status LED state machine.

## Build Metrics

| Metric | Value |
|--------|-------|
| Flash used | 1,072,228 bytes (81.8% of 1,310,720) |
| RAM used | 48,504 bytes (14.8% of 327,680) |
| Binary | firmware/.pio/build/esp32dev/firmware.bin (1.0 MB) |
| Build result | SUCCESS |

## Files Created / Modified

| File | Role | Lines |
|------|------|-------|
| `firmware/src/leds.h` | VSPI + shift-out interface | 5 |
| `firmware/src/leds.cpp` | SPI_MODE0/MSBFIRST 26-byte atomic write | 31 |
| `firmware/src/status_led.h` | Blink state machine interface | 5 |
| `firmware/src/status_led.cpp` | Non-blocking millis() blink (LED_SOLID/SLOW/FAST) | 30 |
| `firmware/src/net.h` | WiFi + HTTPS fetch interface | 6 |
| `firmware/src/net.cpp` | Event-driven WiFi + binary HTTPS GET | 79 |
| `firmware/src/main.cpp` | Orchestration: WDT + polling + stale logic | 79 |

## FIRM-* Requirement Traceability

| Requirement | Description | Source Line |
|-------------|-------------|-------------|
| FIRM-01 | Poll /leds every 30s when WiFi connected | `main.cpp`: `(now - lastFetchMs) >= POLL_INTERVAL_MS` |
| FIRM-02 | 26-byte VSPI MSB-first SPI_MODE0 + LATCH pulse | `leds.cpp`: `SPI.beginTransaction(SPISettings(SPI_FREQ_HZ, MSBFIRST, SPI_MODE0))` + latch toggle |
| FIRM-03 | WiFi reconnect every 5s from loop, never in callback | `net.cpp`: `netLoopReconnect()` with `WIFI_RETRY_INTERVAL`; callback only sets `s_connected` flag |
| FIRM-04 | Zero ledBuf after 90s with no HTTP 200 | `main.cpp`: `memset(ledBuf, 0, LED_BUF_SIZE)` after `CLEAR_TIMEOUT_MS` |
| FIRM-05 | Status LED solid/slow-blink/fast-blink | `main.cpp`: `LED_SOLID` on success, `LED_SLOW` on stale, `LED_FAST` on disconnect |
| FIRM-06 | Transient failures within 90s leave ledBuf untouched | `main.cpp`: `memset` only triggered when `(now - lastSuccessMs) > CLEAR_TIMEOUT_MS` |

## Commits

| Hash | Message |
|------|---------|
| 8a91461 | feat(02-02): implement leds and status_led modules |
| c6059da | feat(02-02): implement net module (WiFi STA + HTTPS fetch) |
| aa2f4d1 | feat(02-02): wire main.cpp orchestration loop |

## Deviations from Plan

### Minor Deviation — getString comment flag

The acceptance criterion `! grep -q "getString" firmware/src/net.cpp` technically fails because the comment on line 63 reads:
> `// Use getStreamPtr()->readBytes — getString() truncates on null bytes (Pattern 3)`

The comment explicitly names `getString()` as the pattern being avoided. No call to `getString()` exists in the code. This is a false-positive from the grep check. Deviation is documentation-only; the implementation follows Pattern 3 exactly.

**Action:** None — comment kept because it explains the rationale for using `getStreamPtr()`.

## Known Stubs

None. All modules are fully implemented and wired. `config.h` values (WIFI_SSID, API_URL, etc.) are intentionally placeholder — this is expected; the user fills them in before flashing (per config.h.example design).

## Threat Flags

None. No new network endpoints, auth paths, or trust boundaries introduced. All network access is outbound client-only (ESP32 → Fly.io HTTPS GET).
