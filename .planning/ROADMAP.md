# Roadmap: BNE PCB — SEQ Train Tracker

## Overview

Three phases in natural build order: first make the data correct and serveable over HTTP, then write ESP32 firmware to consume it and drive shift registers, then design and fabricate the PCB that everything runs on. Each phase delivers something independently testable before the next begins.

## Phases

- [x] **Phase 1: Data Pipeline + Cloud API** - Correct LED bitmask served over HTTP 24/7
- [ ] **Phase 2: ESP32 Firmware** - ESP32 fetches state and drives shift registers correctly
- [ ] **Phase 3: PCB Hardware** - Physical board designed, assembled, and displaying live trains

## Phase Details

### Phase 1: Data Pipeline + Cloud API
**Goal**: Correct LED state is computed from live TransLink data and served as a 26-byte bitmask over a public HTTP endpoint
**Depends on**: Nothing (first phase)
**Requirements**: DATA-01, DATA-02, DATA-03, DATA-04, DATA-05, DATA-06, DATA-07, API-01, API-02, API-03
**Success Criteria** (what must be TRUE):
  1. GET /leds returns exactly 26 bytes where each bit correctly reflects a train at that station/direction/line combination, verified against the live TransLink feed
  2. LEDs for stale vehicle entities (timestamp >5 min old) are suppressed — the bit is 0, not 1
  3. The endpoint continues returning the last valid bitmask during a TransLink API outage rather than an error or empty response
  4. The API is reachable from the public internet (Railway or Render) without a locally running device
**Plans**: 3 plans
  - [x] 01-01-PLAN.md — Rebuild unique_stations.txt with direction column + build LINES4 mapping
  - [x] 01-02-PLAN.md — Direction-aware pipeline: GTFS-RT fetch, staleness filter, last-good state, bit packing
  - [x] 01-03-PLAN.md — Flask app + Docker + Fly.io deploy (public /leds endpoint)

### Phase 2: ESP32 Firmware
**Goal**: ESP32 fetches the LED bitmask every 30s and drives all 26 shift registers correctly, with resilient WiFi and graceful degradation
**Depends on**: Phase 1
**Requirements**: FIRM-01, FIRM-02, FIRM-03, FIRM-04, FIRM-05, FIRM-06
**Success Criteria** (what must be TRUE):
  1. Correct LEDs illuminate on a shift register test board when ESP32 fetches from the live /leds endpoint
  2. Disconnecting and reconnecting WiFi causes the ESP32 to auto-reconnect and resume updates without a power cycle
  3. Blocking the HTTP endpoint for >90s causes all LEDs to clear; restoring it causes LEDs to resume without intervention
  4. The WiFi status LED visually distinguishes connected, disconnected, and no-data states
**Plans**: 3 plans
  - [ ] 02-01-PLAN.md — PlatformIO scaffold + config.h.example template (pioarduino arduino-esp32 3.x)
  - [ ] 02-02-PLAN.md — Core firmware: WiFi reconnect + HTTPS fetch + VSPI shift-out + WDT + 90s timeout + status LED
  - [ ] 02-03-PLAN.md — Hardware verification on ESP32 + breadboarded 74AHCT595 against live Fly.io endpoint

### Phase 3: PCB Hardware
**Goal**: A fabricated PCB with all ~202 LEDs, 26 shift registers, power supply, and passive components assembled and displaying live train positions
**Depends on**: Phase 2
**Requirements**: HW-01, HW-02, HW-03, HW-04, HW-05
**Success Criteria** (what must be TRUE):
  1. All ~202 LEDs illuminate correctly per the bitmask with no missing or stuck LEDs after assembly
  2. The board runs stably under worst-case LED load without voltage sag or overheating the power supply
  3. The complete system runs unattended for 72 hours with no reboots, display corruption, or failed polls
**Plans**: TBD

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Data Pipeline + Cloud API | 3/3 | Complete ✓ | 2026-04-26 |
| 2. ESP32 Firmware | 0/TBD | Not started | - |
| 3. PCB Hardware | 0/TBD | Not started | - |
