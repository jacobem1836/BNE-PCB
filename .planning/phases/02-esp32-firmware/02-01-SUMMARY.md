---
phase: 02-esp32-firmware
plan: 01
subsystem: firmware
tags: [esp32, platformio, arduino, firmware, build-toolchain]
dependency_graph:
  requires: []
  provides: [firmware/platformio.ini, firmware/src/main.cpp, firmware/src/config.h.example]
  affects: [02-02, 02-03]
tech_stack:
  added:
    - pioarduino/platform-espressif32 (arduino-esp32 3.3.8 / ESP-IDF 5.5.4)
    - PlatformIO Core 6.1.19
  patterns:
    - config.h gitignore pattern (credentials never in git)
    - config.h.example checked in with placeholder values
key_files:
  created:
    - firmware/platformio.ini
    - firmware/.gitignore
    - firmware/src/main.cpp
    - firmware/src/config.h.example
  modified: []
decisions:
  - Use pioarduino community platform (not official platformio/espressif32) to get arduino-esp32 3.x and avoid WDT struct API breakage
  - No lib_deps — WiFi.h, HTTPClient.h, SPI.h, esp_task_wdt.h all bundled with the framework
  - LATCH_PIN=5, STATUS_LED_PIN=2 as defaults in config.h.example (user overrides in config.h)
  - SPI_FREQ_HZ=1000000UL (1 MHz conservative default for 26-chip chain)
metrics:
  duration: "7 minutes"
  completed: "2026-04-26"
  tasks_completed: 2
  tasks_total: 2
  files_created: 4
  files_modified: 0
---

# Phase 02 Plan 01: PlatformIO Scaffold and Config Pattern Summary

**One-liner:** PlatformIO project at firmware/ with pioarduino arduino-esp32 3.x, verified build, and config.h.example exposing all 15 macros Plan 02 consumes.

## What Was Built

Scaffolded the `firmware/` subdirectory as a PlatformIO project that compiles an empty ESP32 Arduino sketch using the pioarduino community platform. Established the `config.h` / `config.h.example` credentials pattern so WiFi credentials and the Fly.io API URL never enter git.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Create PlatformIO project skeleton with pioarduino platform | a554589 | firmware/platformio.ini, firmware/.gitignore, firmware/src/main.cpp |
| 2 | Create config.h.example template with all required defines | 102d3ac | firmware/src/config.h.example |

## Verification Results

- `pio run` exits 0, output contains `[SUCCESS]` — confirmed
- `git check-ignore firmware/src/config.h` prints the path — config.h is gitignored
- `git ls-files firmware/` lists exactly 4 files: platformio.ini, .gitignore, src/main.cpp, src/config.h.example
- All 15 macros present in config.h.example

## Platform Decision

Used **pioarduino** community fork instead of official `platformio/espressif32` platform:
- Official platform stalled at arduino-esp32 2.x
- arduino-esp32 3.x changed WDT API from `esp_task_wdt_init(secs, bool)` to struct-based `esp_task_wdt_init(&cfg)` — required for Plan 02 WDT implementation
- pioarduino 55.03.38-1 bundles arduino-esp32 3.3.8 / ESP-IDF 5.5.4

Platform URL pinned to stable tag:
```
https://github.com/pioarduino/platform-espressif32/releases/download/stable/platform-espressif32.zip
```

## Macros Exposed in config.h.example

All 15 macros that Plan 02 will consume via `#include "config.h"`:

| Macro | Value | Requirement |
|-------|-------|-------------|
| WIFI_SSID | "your-ssid" | FIRM-03 |
| WIFI_PASS | "your-password" | FIRM-03 |
| API_URL | "https://your-fly-app.fly.dev/leds" | FIRM-01 |
| LATCH_PIN | 5 | FIRM-02 |
| STATUS_LED_PIN | 2 | FIRM-05 |
| SPI_FREQ_HZ | 1000000UL | FIRM-02 |
| HTTP_CONNECT_TIMEOUT | 5000 | FIRM-01 |
| HTTP_READ_TIMEOUT | 10000 | FIRM-01 |
| POLL_INTERVAL_MS | 30000UL | FIRM-01 |
| CLEAR_TIMEOUT_MS | 90000UL | FIRM-04 |
| WIFI_RETRY_INTERVAL | 5000UL | FIRM-03 |
| WDT_TIMEOUT_MS | 30000 | FIRM-05 |
| LED_BUF_SIZE | 26 | FIRM-02 |
| LED_BLINK_SLOW_MS | 1000 | FIRM-05 |
| LED_BLINK_FAST_MS | 250 | FIRM-05 |

## Stub main.cpp

Plan 02 will completely replace `firmware/src/main.cpp`. The current stub:
```cpp
#include <Arduino.h>
void setup() { Serial.begin(115200); }
void loop() { delay(1000); }
```
exists only to confirm the toolchain compiles end-to-end.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] PlatformIO not installed**
- **Found during:** Task 1 verification step (pio not in PATH)
- **Issue:** `pio` command not available; required to run `pio run` and verify build
- **Fix:** Installed PlatformIO Core 6.1.19 via `pip install platformio`
- **Files modified:** None (system-level install)
- **Commit:** N/A (pre-task setup)

## Known Stubs

- `firmware/src/main.cpp` — intentional stub. Contains only `Serial.begin(115200)` and `delay(1000)`. Plan 02 (02-02-PLAN.md) replaces this with the full firmware implementation.

## Threat Flags

None — no network endpoints, auth paths, or trust boundaries introduced. firmware/ contains only build config and a stub sketch.

## Self-Check: PASSED

Files verified:
- firmware/platformio.ini: FOUND
- firmware/.gitignore: FOUND
- firmware/src/main.cpp: FOUND
- firmware/src/config.h.example: FOUND

Commits verified:
- a554589 (Task 1): FOUND
- 102d3ac (Task 2): FOUND
