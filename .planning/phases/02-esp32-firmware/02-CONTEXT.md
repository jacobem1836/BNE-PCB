# Phase 2: ESP32 Firmware - Context

**Gathered:** 2026-04-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Write ESP32 firmware that polls GET /leds every 30s, decodes the 26-byte bitmask from the Phase 1 cloud API, and drives all 26 daisy-chained 74AHCT595 shift registers via hardware SPI. Includes resilient WiFi reconnection, graceful degradation on HTTP failure, and a status LED. No PCB layout or hardware fabrication (Phase 3). No changes to the Python cloud API (Phase 1).

</domain>

<decisions>
## Implementation Decisions

### Build Toolchain
- PlatformIO (VS Code extension) as the build system — git-friendly, library management, better than Arduino IDE for repo-tracked projects
- Arduino framework on ESP32 — familiar APIs (WiFi.h, HTTPClient.h, SPI.h), well-documented, works out of the box
- `firmware/` subdirectory at repo root with `platformio.ini` — keeps firmware isolated from Python cloud API code
- `firmware/src/config.h` (gitignored, with `config.h.example` checked in) stores `WIFI_SSID`, `WIFI_PASS`, `API_URL` — simple for a personal device

### SPI & Shift Register Output
- Hardware SPI (VSPI, default ESP32 pins: MOSI=23, SCLK=18) — fast, CPU-free, matches FIRM-02
- MSB-first bit ordering within each byte — matches Phase 1 API bit ordering (register 0 bit 7 = LED 0)
- Dedicated GPIO for latch (RCLK), toggled after full 26-byte SPI transfer — all 208 LEDs update atomically
- Clear all LEDs (26 zero bytes) after 90s with no successful HTTP response (FIRM-04); retain last state during transient failures <90s (FIRM-06)

### WiFi Status LED & Resilience
- Status LED patterns (FIRM-05): solid = connected+data; slow blink 1s = connected+no data; fast blink 250ms = disconnected
- WiFi reconnect: `WiFi.begin()` retry loop on disconnect, attempt every 5s (FIRM-03)
- Hardware WDT at 30s — reboot if firmware hangs (network stack can get stuck)
- API endpoint URL in `config.h` alongside WiFi credentials, gitignored

### Claude's Discretion
- Specific GPIO pin for latch and status LED
- platformio.ini board target and framework version
- Task structure (single-core loop vs FreeRTOS tasks)
- HTTP timeout value
- config.h.example template format

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `api/app.py:leds()` — The endpoint firmware calls: `GET /leds` returns 26 raw bytes, Content-Type application/octet-stream, Cache-Control no-store
- `api/pipeline.py` — Phase 1 pipeline; no firmware reuse, but documents the 26-byte bitmask format
- `fly.toml` — Fly.io deployment config; firmware needs the deployed URL as `API_URL` in config.h

### Established Patterns
- No existing firmware code — Phase 2 is greenfield ESP32 C/C++
- Phase 1 bitmask: 26 bytes × 8 bits = 208 bits, ~202 used, 6 padding bits at end
- Bit ordering: MSB-first per byte, byte 0 = shift register 0 output (QH→QA order)

### Integration Points
- Firmware connects to cloud API deployed on Fly.io from Phase 1
- `firmware/src/config.h` must set `API_URL` to the live Fly.io endpoint

</code_context>

<specifics>
## Specific Ideas

- Include a `config.h.example` checked into git showing placeholder values, so the repo is usable without exposing credentials
- Hardware WDT: `esp_task_wdt_init(30, true)` then `esp_task_wdt_add(NULL)` in setup, `esp_task_wdt_reset()` in loop
- Atomic LED update: transfer all 26 bytes via SPI then pulse latch GPIO — avoids partial display states mid-update

</specifics>

<deferred>
## Deferred Ideas

- OTA firmware updates (FIRM-07) — v2 requirement, Phase 2 or later
- Multiple SSID fallback — not required for a personal device at one location
- WiFiManager AP provisioning — overkill for personal use; config.h is sufficient

</deferred>
