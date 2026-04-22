# Research Summary

## Stack Recommendation

Use 74AHCT595 shift registers (26 chips daisy-chained) driving discrete single-colour LEDs, controlled by an ESP32 running the Arduino framework via PlatformIO. The Python pipeline already handles all the hard data work — extend it with `paho-mqtt` to publish a 26-byte binary bitmask to a local Mosquitto broker, and have the ESP32 subscribe via `espMqttClient` (not PubSubClient — it blocks on reconnect). This stack is simple, reliable, and maps the existing codebase directly to hardware with minimal new code.

## Key Findings

- The 26-byte binary bitmask payload (one bit per LED) feeds directly into `SPI.transfer()` with zero parsing overhead — no JSON, no ArduinoJson, no heap fragmentation risk.
- Use `espMqttClient` not `PubSubClient`. PubSubClient blocks for 8+ seconds on reconnect, triggering the ESP32 watchdog and causing reboot loops.
- The 74HC595 requires 3.5V minimum HIGH on a 5V supply but ESP32 outputs 3.3V — use the 74AHCT595 (same pinout, accepts 3.3V input on 5V supply).
- Power budget worst-case is 4.5A at 5V — a USB charger will not cut it. Use a dedicated 5V/5A regulated supply. Practical load is 30–60 LEDs at a time.
- `direction_id` in GTFS-RT is agency-defined — its meaning (0 = inbound?) is not standardised. Cross-reference with `trips.txt` and validate empirically.
- MQTT `retain=True` means the ESP32 instantly receives current state on reconnect without waiting for the next 30s poll cycle — don't skip it.
- TransLink GTFS-RT vehicle entities have individual `timestamp` fields. Entities >5 minutes old should suppress the LED — don't display stale position as current.

## Table Stakes Features

- Train position → LED on (core — partially implemented)
- Direction-aware LEDs (inbound vs outbound rows — not yet implemented)
- Auto-reconnect WiFi without power cycling
- Retain last known LED state during transient API failure
- WiFi connectivity indicator (single status LED or blink pattern)
- Data freshness indicator (distinguish "no trains" from "API down")
- Brightness control
- Night mode / on-off schedule

## Critical Decisions to Make

1. **Power supply voltage: 5V or 3.3V for LED array?** Determines 74AHCT595 vs 74HC595. Must be decided before schematic.
2. **Total LED count and physical layout?** ~202 LEDs determines shift register count and full wiring. Must be locked before PCB layout.
3. **Broker host: laptop or Raspberry Pi?** If the display needs to run 24/7 unattended, the pipeline and broker need an always-on device.
4. **LED state machine: solid-only or solid + blink?** Requires verifying TransLink feed populates `current_status` consistently before building firmware state machine.
5. **Does TransLink populate `INCOMING_AT`?** Check empirically from live feed before designing around it.

## Top Pitfalls to Avoid

1. **PubSubClient on reconnect** — blocks 8+ seconds and reboots the ESP32; use `espMqttClient` from day one.
2. **Undersized power traces** — route 5V/GND at 2–3mm minimum or use copper pours; signal-width traces will heat and fail under LED load.
3. **Missing decoupling caps on 74HC595** — one 100nF ceramic cap per IC at VCC/GND pins; skipping causes bit corruption across the chain beyond ~4 chips.
4. **Heap fragmentation after days of runtime** — pre-allocate `uint8_t ledBits[26]` as a global and reuse it; never malloc inside `loop()`; soak-test 72h before declaring stable.
5. **Stale GTFS-RT positions displayed as current** — check each entity's individual `timestamp`, not just the feed header; suppress LED if entity is >5 minutes old.
