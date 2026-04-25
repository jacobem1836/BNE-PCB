# Requirements: BNE PCB — SEQ Train Tracker

**Defined:** 2026-04-22
**Core Value:** A glanceable physical LED display showing where every SEQ train is right now

## v1 Requirements

### Data Pipeline

- [ ] **DATA-01**: Pipeline polls TransLink GTFS-RT API every 30s for vehicle positions
- [ ] **DATA-02**: Pipeline parses protobuf feed to extract stop_id, route_id, direction_id per vehicle
- [ ] **DATA-03**: Pipeline maps stop_id → parent station → LED index (inbound or outbound row)
- [ ] **DATA-04**: Pipeline maps route_id → train line (using color/prefix codes)
- [ ] **DATA-05**: Direction is determined from the 4-char route_id prefix (SOURCE+DEST encoding); no direction_id or trips.txt cross-reference is required.
- [ ] **DATA-06**: Pipeline suppresses LEDs for vehicle entities with individual timestamp >5 minutes old (stale position)
- [ ] **DATA-07**: Pipeline retains last good LED state and serves it during TransLink API failure (display stays lit, not dark)

### Cloud API

- [ ] **API-01**: API endpoint serves current LED bitmask as 26 raw bytes (GET /leds)
- [ ] **API-02**: API is deployed to a cloud service (Railway or Render) for 24/7 availability without a local device
- [ ] **API-03**: API returns last valid state on TransLink API failure — not an error or empty response

### ESP32 Firmware

- [ ] **FIRM-01**: ESP32 fetches LED state via HTTP GET /leds every 30s
- [ ] **FIRM-02**: ESP32 decodes 26-byte bitmask and shifts out via hardware SPI to daisy-chained shift registers
- [ ] **FIRM-03**: ESP32 auto-reconnects WiFi on connection loss without requiring power cycle
- [ ] **FIRM-04**: ESP32 clears all LEDs if no successful HTTP response for >90s (3 missed polls)
- [ ] **FIRM-05**: Single WiFi status LED indicates connected / disconnected / no data
- [ ] **FIRM-06**: ESP32 retains last known LED state during transient HTTP failure (doesn't go dark immediately)

### Hardware / PCB

- [ ] **HW-01**: PCB has ~202 discrete single-colour LEDs — one per station per direction per line, all SEQ lines
- [ ] **HW-02**: 26× 74AHCT595 shift registers daisy-chained, driven via ESP32 hardware SPI (MOSI/SCLK/latch)
- [ ] **HW-03**: 5V/5A regulated power supply (dedicated supply, not USB charger)
- [ ] **HW-04**: 100nF ceramic decoupling capacitor per 74AHCT595, placed at VCC/GND pins
- [ ] **HW-05**: Current-limiting resistors per LED sized for chosen LED forward voltage at 10–20mA

## v2 Requirements

### Display

- **DISP-01**: Brightness control — adjust LED brightness globally (PWM or addressable)
- **DISP-02**: Night mode — schedule-based auto-dim or off between set hours
- **DISP-03**: Solid vs. blink LED states — solid = STOPPED_AT, blink = IN_TRANSIT_TO (requires validating TransLink populates current_status reliably)

### Firmware

- **FIRM-07**: OTA firmware update support — flash new firmware over WiFi without USB

## Out of Scope

| Feature | Reason |
|---------|--------|
| Web dashboard / mobile app | Personal display only — LEDs are the interface |
| Screen or text display | LED-only by design |
| Enclosure / case | Bare PCB is the aesthetic |
| Selling or distributing | Personal use only |
| Audio output | Not relevant |
| Individual train IDs / ETA times | Too much information for an LED display |
| Full ESP32-native protobuf parsing | Complexity not justified when cloud API is simpler |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| DATA-01 | Phase 1 | Pending |
| DATA-02 | Phase 1 | Pending |
| DATA-03 | Phase 1 | Pending |
| DATA-04 | Phase 1 | Pending |
| DATA-05 | Phase 1 | Pending |
| DATA-06 | Phase 1 | Pending |
| DATA-07 | Phase 1 | Pending |
| API-01 | Phase 1 | Pending |
| API-02 | Phase 1 | Pending |
| API-03 | Phase 1 | Pending |
| FIRM-01 | Phase 2 | Pending |
| FIRM-02 | Phase 2 | Pending |
| FIRM-03 | Phase 2 | Pending |
| FIRM-04 | Phase 2 | Pending |
| FIRM-05 | Phase 2 | Pending |
| FIRM-06 | Phase 2 | Pending |
| HW-01 | Phase 3 | Pending |
| HW-02 | Phase 3 | Pending |
| HW-03 | Phase 3 | Pending |
| HW-04 | Phase 3 | Pending |
| HW-05 | Phase 3 | Pending |

**Coverage:**
- v1 requirements: 21 total
- Mapped to phases: 21
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-22*
*Last updated: 2026-04-25 — DATA-05 revised to reflect locked decision D-01 (4-char prefix encoding, no trips.txt)*
