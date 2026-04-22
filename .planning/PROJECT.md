# BNE PCB — SEQ Train Tracker

## What This Is

A custom PCB display device that shows real-time train positions across the entire SEQ (South East Queensland) rail network. Each train line is represented by two rows of LEDs (inbound and outbound), with one LED per station per direction — lighting up when a train is at that station. Driven by an ESP32 with live data from the TransLink GTFS-RT API.

## Core Value

A glanceable physical display showing where every SEQ train is right now — purely through LEDs on a bare PCB.

## Requirements

### Validated

- ✓ Poll TransLink GTFS-RT API for real-time vehicle positions — existing
- ✓ Parse protobuf GTFS-RT feed (vehicle position entities) — existing
- ✓ Map stop IDs → parent stations via lookup table — existing
- ✓ Map route IDs → line color codes — existing
- ✓ Map (station, line) combinations → LED indices — existing
- ✓ Filter GTFS static data to SEQ rail stops and routes only — existing
- ✓ Polling loop with configurable interval — existing

### Active

- [ ] Direction-aware LED mapping — two LEDs per station per line (inbound vs. outbound)
- [ ] Decide and finalize LED type (addressable WS2812B vs. discrete)
- [ ] ESP32 firmware to receive train state and drive LEDs
- [ ] Data pipeline → ESP32 communication (WiFi/MQTT/serial TBD)
- [ ] Full PCB layout covering all SEQ lines and stations
- [ ] LED-on logic: define when a train "is at" a station (positional threshold or current stop)

### Out of Scope

- Web dashboard or mobile app — personal display only, LEDs are the interface
- Audio or additional output — LED-only
- Selling or distributing the device — personal use

## Context

- Existing Python codebase already handles GTFS-RT fetching and stop/line/LED mapping
- TransLink exposes GTFS-RT at `https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail`
- Current mapping uses single-letter color codes per line (e.g. "r", "y", "b") tied to LED indices
- ESP32 chosen for WiFi capability and GPIO count; LED type not yet decided
- All SEQ lines in scope — Airport, Gold Coast, Ipswich, Springfield, Caboolture, Sunshine Coast, Redcliffe Peninsula, Cleveland, Beenleigh, Inner City

## Constraints

- **Hardware**: ESP32 — GPIO count limits how many LEDs can be driven directly; likely needs shift registers or addressable LEDs
- **Data**: TransLink GTFS-RT API — rate limits unknown, current polling interval 30s
- **Form factor**: Bare PCB — no enclosure, purely functional display object
- **Power**: USB-powered (assumed), no battery requirement

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| ESP32 as controller | WiFi built-in, sufficient GPIO, cheap | — Pending |
| LED type (addressable vs. discrete) | Addressable = fewer pins, discrete = simpler firmware | — Pending |
| Data pipeline location (ESP32-native vs. companion device) | ESP32 can do HTTP/protobuf but Python pipeline already exists | — Pending |
| Polling interval (30s) | Balances API load with display freshness | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-22 after initialization*
