# Pitfalls Research

**Project:** BNE PCB — SEQ Train Tracker
**Researched:** 2026-04-22
**Confidence:** HIGH (PCB, power, ESP32 stability), MEDIUM (GTFS-RT SEQ-specific), MEDIUM (direction detection)

---

## PCB Design Pitfalls

### Critical: Undersized Power and Ground Traces

**What goes wrong:** Power rails routed with default signal-width traces (0.1–0.25 mm). At full LED load, 25 daisy-chained 74HC595s plus up to 200 LEDs drawing 20 mA each can demand 2–4 A on the 5V rail. A 0.25 mm trace on 1 oz copper carries roughly 0.3 A before exceeding a 10 °C temperature rise — it will heat, brown, and eventually fail.

**Why it happens:** KiCad/EasyEDA default trace widths are for signal lines. Hobbyists route power the same way.

**Prevention:**
- Use IPC-2221 trace width calculator before routing. At 4 A with 10 °C rise on 1 oz copper (external layer), you need roughly 4 mm or wider.
- In practice: route your 5V and GND rails at 2–3 mm minimum. Consider copper pours for both power rails on a single-sided board instead of traces.
- On a single-sided board without a ground plane, run wide GND traces parallel to the 5V rail the full length of the LED array.

**Warning signs:** Trace discolouration, warm smell, intermittent LED failures at far end of chain.

**Phase:** PCB layout phase, before sending for fabrication.

---

### Critical: Missing or Misplaced Decoupling Capacitors on 74HC595

**What goes wrong:** When a 74HC595 latches and switches multiple outputs simultaneously, it causes transient current spikes on the VCC/GND pair. Without local decoupling, this injects noise onto the supply rail that corrupts adjacent shift registers in the chain — producing random bit flips, flickering, or full-chain corruption.

**Why it happens:** The effect is invisible in simulation and on breadboards with short wires. It only manifests when PCB traces have real inductance and capacitance, especially at >3 chained ICs.

**Prevention:**
- Place one 100 nF ceramic (X7R or X5R, 0402 or 0603) capacitor directly at VCC-to-GND for **each 74HC595**, as close to the IC as physically possible — same side of the board, traces < 5 mm.
- Add one bulk 10–47 µF electrolytic capacitor near the 5V input connector to stabilise the overall rail.
- Do NOT put the capacitor on the latch pin (a common mistake found in tutorial schematics). It belongs across VCC and GND pins of the IC.

**Warning signs:** Random pixels lighting on wrong LEDs, data corruption that only appears after chaining >4 ICs.

**Phase:** Schematic review before PCB layout.

---

### Critical: /OE and /SRCLR Left Floating

**What goes wrong:** Pin 13 (/OE, active-low output enable) left floating or tied high means all 74HC595 outputs are permanently tri-stated — no current flows, no LEDs light. Pin 10 (/SRCLR, active-low clear) left floating or tied low keeps the shift register cleared — data clocked in is immediately erased.

**Why it happens:** Introductory tutorials often wire only the four functional pins (SER, SRCLK, RCLK, QH') and ignore /OE and /SRCLR.

**Prevention:**
- Tie /OE (pin 13) directly to GND on the schematic. No resistor, no control — always enabled.
- Tie /SRCLR (pin 10) directly to VCC. No resistor, no control — never cleared.
- Add these pull connections to your schematic symbol checklist.

**Warning signs:** LEDs refuse to light despite correct firmware; scope shows valid SPI data but no output switching.

**Phase:** Schematic phase.

---

### Moderate: SPI Clock Integrity Over Long Daisy Chains

**What goes wrong:** With 25 shift registers daisy-chained, the CLOCK and DATA signals travel the entire PCB length. Long traces without ground return paths accumulate capacitance and inductance, causing signal edges to slow and round. At high SPI clock speeds (>1 MHz), the shift register may misread bits at the far end, producing bit slippage — LEDs shifted one position from their expected station.

**Why it happens:** Hobbyist PCBs route clock lines like any other digital signal without considering transmission-line effects.

**Prevention:**
- Use hardware SPI on the ESP32 (SPI.h), not bit-bang shiftOut(). Hardware SPI produces cleaner edges.
- Keep SPI clock at 1 MHz or below for a 25-IC chain. 74HC595 at 5V is rated up to 25 MHz, but signal integrity — not IC speed — is the actual limit with long traces.
- Route clock and data traces with ground traces or a ground pour alongside them.
- Place a 33–100 Ω series resistor on the CLOCK and DATA lines at the ESP32 output end to dampen ringing.
- Buffer the clock and data signals with a 74HC244 or similar buffer if the chain exceeds ~15 ICs.

**Warning signs:** Bit errors that only appear when all 25 ICs are populated; errors that disappear when you slow the clock.

**Phase:** PCB layout phase. Test with full chain before final board.

---

### Minor: Missing Current-Limiting Resistors

**What goes wrong:** LEDs connected directly between 74HC595 output and GND with no series resistor will draw maximum forward current (potentially 35+ mA, vs. the 20 mA intended). The 74HC595 can source/sink up to 35 mA per pin, but total package current is limited to 70 mA — with 8 outputs, the IC becomes a thermal concern and output voltage sags, causing adjacent LEDs to be dimmer.

**Prevention:**
- Include a series resistor on every LED. For 5V supply, red LEDs (Vf ~2.0 V), target 20 mA: R = (5V - 2.0V) / 0.020 A = 150 Ω. Use 150–220 Ω for red/yellow, 100–150 Ω for blue/white (higher Vf ~3.2 V).
- Place resistors in the schematic before PCB layout — moving them later is disruptive.

**Phase:** Schematic phase.

---

## ESP32 Stability Pitfalls

### Critical: PubSubClient Blocking on Reconnect

**What goes wrong:** When the MQTT broker is unreachable (WiFi drop, broker restart, network hiccup), `PubSubClient::connect()` blocks synchronously for its TCP timeout period. During this block, the ESP32's task watchdog timer (TWDT) triggers — the device reboots. The reboot reconnects, things seem fine, but this cycle repeats every time the network drops. Worse, the reconnect loop itself can spin tightly with no `delay()` or `yield()`, starving the WiFi stack's background tasks and preventing recovery.

**Why it happens:** PubSubClient is synchronous. Most Arduino tutorials use a `reconnect()` function called from `loop()` with no timeout guard or watchdog feed.

**Prevention:**
- Add a non-blocking reconnect strategy: attempt once per iteration of loop(), check `millis()` to throttle retries to one attempt per 5 seconds.
- Feed the watchdog explicitly (`esp_task_wdt_reset()`) inside any long-blocking section if you cannot avoid it.
- Alternatively, implement a periodic scheduled reboot (every 24h via `esp_restart()`) as a safety net for any undetected stuck state.
- Consider `AsyncMqttClient` (ESPAsyncTCP-based) as a non-blocking alternative, though it requires more careful callback architecture.

**Warning signs:** ESP32 reboots every time the WiFi router restarts; device never fully recovers without a power cycle.

**Phase:** Firmware development phase — build the reconnect loop correctly from the start.

---

### Critical: Heap Fragmentation Causing Crashes After Days of Runtime

**What goes wrong:** The ESP32 has roughly 320 KB DRAM. The WiFi stack and MQTT library constantly allocate and free variably-sized buffers. Over hours or days, free heap remains numerically stable but the *largest contiguous free block* shrinks as memory becomes fragmented into many small unusable gaps. Eventually, a routine allocation (ArduinoJson parse, MQTT receive buffer) fails, triggering a crash or entering an error state that never self-recovers.

**Key distinction:** Total free heap dropping = memory leak. Total free heap stable but allocations failing = fragmentation. They need different fixes.

**Prevention:**
- Minimise dynamic allocation in the main loop. Pre-allocate your LED state buffer at boot and reuse it: `uint8_t ledState[25];` — stack or global, never `malloc` inside loop.
- If using ArduinoJson, use `StaticJsonDocument<N>` (stack allocated) not `DynamicJsonDocument` (heap allocated).
- Monitor heap health at runtime: periodically log both `ESP.getFreeHeap()` AND `ESP.getMaxAllocHeap()` (largest free block). If max block is shrinking while total is stable, fragmentation is the issue.
- Fragmentation ratio: `1 - (maxAllocHeap / totalFreeHeap)`. Above 0.5 is a warning sign.

**Warning signs:** Device runs fine for 2–3 days, then starts failing to receive MQTT messages; heap appears non-zero but allocations fail.

**Phase:** Firmware development. Test with a 72h soak before declaring the firmware stable.

---

### Moderate: WiFi "Functionally Dead" State

**What goes wrong:** ESP32 `WiFi.status()` returns `WL_CONNECTED`, the MQTT client reports connected, but no data is actually moving — the WiFi stack has entered a zombie state where it believes it is connected but the underlying TCP/IP session is stale. This happens most commonly after the router restarts, DHCP lease renewal fails, or a brief interference event.

**Why it happens:** The ESP32's WiFi stack does not always surface layer-2 disconnect events to the Arduino application layer immediately. The status API can lag reality by minutes.

**Prevention:**
- Do not rely solely on `WiFi.status()`. Use a heartbeat/keepalive: publish a small MQTT ping or check `client.connected()` + `client.loop()` response on every cycle.
- Enable MQTT keepalive (PubSubClient default is 15 s — keep it or lower it). If the broker does not receive a PINGREQ within the keepalive window, it closes the session, and the ESP32 will see a disconnect on the next `loop()` call.
- Implement total network recheck: if no successful MQTT message received for >5 minutes, force `WiFi.disconnect()` + `WiFi.begin()` + broker reconnect.

**Warning signs:** Display freezes at last-known train position; no crash, no reboot, just silent staleness.

**Phase:** Firmware development + soak testing.

---

### Moderate: WiFi On/Off Cycles Causing Memory Leaks

**What goes wrong:** Repeatedly calling `WiFi.disconnect()` and `WiFi.begin()` in reconnect loops has known memory leak behaviour in the Arduino ESP32 core (documented in arduino-esp32 issues #5990, #10664). Each cycle can drop free heap by tens of kilobytes. After enough cycles, the device is out of memory.

**Prevention:**
- Keep WiFi always on. Never call `WiFi.disconnect()` unless you intend to stay disconnected for an extended period.
- For reconnect on drops: reconnect at the MQTT/TCP layer (`client.connect(...)`) first, before touching the WiFi layer. Only reinitialise WiFi if the MQTT reconnect fails repeatedly after multiple attempts.
- If you do need to reinitialise WiFi, pair it with an `esp_restart()` rather than attempting a hot reset — a clean boot avoids the leaked state.

**Phase:** Firmware development. Design the reconnect strategy before first flash.

---

### Minor: Task Watchdog Triggers During SPI Shift-Out

**What goes wrong:** Shifting 25 bytes into 25 daisy-chained 74HC595s takes time. At 1 MHz SPI, 25 bytes = 200 µs — fine. But if you accidentally drop to bit-bang shiftOut() at ~50 kHz effective rate, that's 4 ms. In a tight loop doing this frequently with no yield, the ESP32 TWDT (default 5 s timeout) eventually triggers.

**Prevention:**
- Use hardware SPI (`SPI.transfer()` or `SPI.writeBytes()`). Hardware SPI is non-blocking and fast.
- If using bit-bang for any reason, add `yield()` or `vTaskDelay(1)` in the shift loop.
- Do not busy-loop on MQTT or WiFi with no delay — always have a `delay()` or `client.loop()` call that yields to the FreeRTOS scheduler.

**Phase:** Firmware development.

---

## GTFS-RT Data Quality Pitfalls

### Critical: Stale Feed — Vehicles Frozen at Last Known Position

**What goes wrong:** The Translink GTFS-RT feed publishes a `timestamp` field on each entity (VehiclePosition) and a header `timestamp` on the whole feed. If the upstream telemetry system lags (GPS outage on train, backend processing delay, network issue), the feed entity's timestamp becomes old while the pipeline continues to display that position as current. Your display would show a train frozen at a station for 10–20 minutes with no indication it is stale data.

**GTFS-RT spec context:** A VehiclePosition entity is considered stale after 15 minutes from its individual `timestamp` field. The whole feed is considered stale if the header timestamp is >15 minutes old (TIMESTAMP_PAST warning) or >1 hour (feed discarded entirely by consumers).

**Prevention:**
- In the Python pipeline, check the `timestamp` field on each VehiclePosition entity, not just the feed header. If an entity's timestamp is >5 minutes old, treat that vehicle as position-unknown — do not light the LED.
- Log stale entity counts per polling cycle. If >20% of trains are stale simultaneously, it likely indicates a feed outage rather than individual train tracking failures.
- The pipeline currently polls every 30 s — a 5-minute staleness threshold gives 10 poll cycles before declaring a vehicle lost.

**Warning signs:** Multiple train LEDs freeze simultaneously during peak hours; single LED frozen for >5 minutes.

**Phase:** Data pipeline phase (Python, before MQTT publish).

---

### Critical: Ghost Trains — Cancelled Trips Not Removed

**What goes wrong:** When a train trip is cancelled (due to industrial action, breakdown, or scheduling change), the vehicle may disappear from the VehiclePositions feed, but if there is no corresponding CANCELED trip update in the TripUpdates feed, the pipeline has no signal to turn off the LED. Separately, a vehicle that completes its run but whose final `VehiclePosition` entity is not removed from the feed will remain in your pipeline as an active train until the feed evicts it.

**Why it happens:** The GTFS-RT spec requires agencies to emit explicit CANCELED TripUpdate records, but compliance is imperfect. Translink is a real-world agency — implementation gaps exist.

**Prevention:**
- Cross-reference VehiclePositions with TripUpdates: if a trip_id has a CANCELED status in the TripUpdates feed, suppress the LED regardless of VehiclePositions.
- Apply the entity staleness check (above) as a secondary filter — a ghost train's entity will age out within 5–15 minutes.
- Implement a maximum LED "on" duration: if a specific LED has been on for >60 minutes continuously, flag it for review (real trains don't sit at one station for an hour in normal operation).

**Warning signs:** LEDs that remain lit after trains have clearly departed; LEDs lit for entire off-peak periods.

**Phase:** Data pipeline phase + testing against live feed.

---

### Moderate: Missing Vehicles During High-Load Periods

**What goes wrong:** The VehiclePositions feed may simply omit entities for some trains during peak hour, track works, or event days (concerts, sporting events). Research on GTFS-RT feeds found approximately 30% of records had matching errors between vehicle IDs, trip IDs, and route shapes. For SEQ specifically, not all rolling stock is equipped with real-time tracking, and the feed only covers "vehicles equipped with real-time tracking technology."

**Prevention:**
- Do not infer a missing vehicle = "no train" for the purpose of display. Treat it as "position unknown" — turn the LED off.
- Log missing vehicle counts over time to understand baseline coverage. If you expect 80 active trains at 8 AM but only receive 55 vehicle positions, 25 are simply not tracked.
- Do not try to interpolate "expected" positions from the static schedule for vehicles not in the RT feed — you will display phantom trains.

**Warning signs:** Noticeably fewer LEDs lit during peak hour than you'd expect from looking out the window.

**Phase:** Testing phase against live feed. Calibrate expectations before declaring the display "wrong."

---

### Moderate: trip_id Matching Failures

**What goes wrong:** Vehicle positions are linked to trips via `trip_id`. The static GTFS schedule assigns trip_ids, and the RT feed references them. If the Translink backend generates ephemeral or amended trip_ids for unplanned services (bus replacement, short-working), these will not match any trip_id in your static GTFS data. The vehicle appears in the feed but cannot be placed on any route or line — it is invisible to your pipeline.

**Prevention:**
- Build your pipeline to skip gracefully when a `trip_id` in the RT feed has no match in your static GTFS data. Log unmatched trip_ids but do not crash or error.
- Refresh your static GTFS data regularly (at minimum weekly). Translink publishes an updated static GTFS bundle — route changes, new services, and trip_id formats can change in it.
- Consider keying off `route_id` as a fallback when `trip_id` is unavailable or unmatched. `route_id` is more stable.

**Phase:** Data pipeline phase.

---

## Power & LED Pitfalls

### Critical: Underestimating Total Current Draw

**What goes wrong:** 150–200 discrete LEDs at 20 mA each at peak = 3–4 A on the 5V rail. A USB 2.0 port supplies 0.5 A (2.5 W). A standard "5V 2A" USB charger supplies 2 A (10 W). Neither is sufficient for all LEDs lit simultaneously. The power supply browns out, the ESP32 resets, shift registers latch garbage data.

**Numbers for this project:**
- 200 LEDs × 20 mA = 4,000 mA = 4 A at 5V = 20 W LED load
- ESP32 peak WiFi transmit: ~500 mA
- 25 × 74HC595 quiescent: ~25 × 1 mA = 25 mA (negligible)
- **Total worst-case: ~4.5 A at 5V = 22.5 W**
- With 20% headroom: **5.4 A / 27 W minimum PSU rating**

**Practical reality:** All 200 LEDs will never be on simultaneously (you rarely have 200 trains active at once). Realistic peak is probably 30–60 LEDs lit, or 0.6–1.2 A LED draw. But design the power supply for worst-case.

**Prevention:**
- Use a regulated 5V supply rated for at least 5 A (25 W). Options:
  - Dedicated 5V/5A bench supply or enclosed PSU module (e.g., Mean Well RS-25-5, ~$15 AUD)
  - A quality USB-C PD trigger board set to 5V from a 65W+ PD charger
  - NOT a standard USB charger unless you are certain simultaneous LED count is capped low
- Add a polyfuse or blade fuse (3–5 A) on the 5V input for protection.
- Verify your PCB power trace widths can carry the full current (see PCB Design Pitfalls above).

**Warning signs:** ESP32 resets when multiple LEDs light simultaneously; LEDs near the far end of the chain are dimmer than those near the power input.

---

### Moderate: Voltage Drop Across Long LED Chains

**What goes wrong:** Even with adequate supply current, resistive drop across the PCB power rail means LEDs at the far end of the board receive less than 5V. At 4 A through a 100 mm × 1 mm trace on 1 oz copper (resistance ~17 mΩ), the drop is ~70 mV — small. But if the trace is narrower or the full 4 A flows through a long run, the drop becomes visible: far-end LEDs are noticeably dimmer than near-end LEDs.

**Prevention:**
- Enter power from both ends of the PCB (daisy-in and daisy-out), or at least from the centre, to halve the maximum current run length.
- Use copper pours for VCC and GND rather than point-to-point traces.
- Size current-limiting resistors conservatively — a slightly dimmer LED is better than an over-driven one.

**Phase:** PCB layout phase.

---

### Minor: 74HC595 Package Current Limit

**What goes wrong:** The 74HC595 datasheet specifies a maximum total package current of 70 mA (sum of all sourcing outputs) and 70 mA (sum of all sinking outputs). With 8 LEDs per IC at 20 mA each, simultaneous full-on would require 160 mA through the package — more than double the limit. The IC will thermally limit, output voltage sags, and the IC degrades over time.

**Prevention:**
- Limit simultaneous LEDs per 74HC595 to 3–4 at 20 mA (70 mA / 20 mA = 3.5). This is fine in practice for a train display — at most 2–3 trains will be on any given 8-station segment at once.
- If a line segment is crowded (e.g., inner city stations with high train frequency), reduce individual LED current to 10 mA by adjusting series resistors. LEDs are still visible at 10 mA in indoor lighting.
- Alternatively, use the TPIC6B595 (drop-in replacement for 74HC595 with 150 mA open-drain outputs) for segments where all 8 LEDs might light simultaneously.

**Phase:** Schematic phase — check worst-case per IC before finalising resistor values.

---

## Direction Detection Pitfalls

### Critical: direction_id Is Unreliable as Sole Direction Signal

**What goes wrong:** The `direction_id` field in GTFS-RT vehicle positions (and the static trips.txt) is described in the spec as "experimental" despite being added in 2015. Its values (0 and 1) have no inherent meaning — they distinguish one direction from the other, but which value means "inbound" vs. "outbound" is defined per agency in trips.txt and is not consistent across feeds or even within a feed over time. If Translink changes their convention (or if your trips.txt is stale), direction detection silently inverts — outbound trains show on the inbound LED row.

**Prevention:**
- Do not rely solely on `direction_id`. Cross-reference with trip_id from the static GTFS trips.txt to confirm which direction_id value corresponds to which physical direction for each route.
- Validate empirically: during live testing, watch a known train (e.g., a Gold Coast-bound train from Roma Street at a scheduled departure time) and confirm the LED lights on the correct row. This is a mandatory QA step.
- Store your own direction mapping table, derived from trips.txt at import time, rather than trusting the integer value in the live feed.

**Warning signs:** Inbound and outbound LEDs appear correct at first but are swapped for some lines; direction inversion on a specific route only.

**Phase:** Data pipeline direction-mapping phase. Validate before PCB layout is committed.

---

### Critical: Bearing Field Often Absent or Wrong

**What goes wrong:** The `bearing` field in VehiclePosition (degrees clockwise from north) is optional in the GTFS-RT spec, and many agencies do not populate it. For agencies that do, the spec says bearing should not be deduced from previous positions — but in practice, many backend systems compute it exactly that way, and it can be noisy or 180° wrong when the train is stopped or reversing. If your pipeline uses bearing to infer direction when `direction_id` is absent, you will get incorrect results for stationary or slow-moving trains.

**Prevention:**
- Do not use `bearing` as a direction signal. Use it only as a supplementary sanity check if at all.
- Primary direction source: `direction_id` from the RT feed, cross-validated against static trips.txt.
- Secondary direction source: compare `current_stop_sequence` to the trip's stop_times.txt — if stop_sequence is ascending, the vehicle is travelling in the defined direction.

**Phase:** Data pipeline phase.

---

### Moderate: stop_sequence-Based Position Is Discrete, Not Spatial

**What goes wrong:** The GTFS-RT spec's `current_stop_sequence` tells you which stop the vehicle is approaching or at. For a display with one LED per station, this is exactly what you want — but only if the LED maps to the same granularity as the stop sequence. If your LED count is lower than the actual stop count (i.e., you are grouping stations or omitting minor stops), a train will appear to jump between LEDs non-linearly as it traverses grouped stations.

**Prevention:**
- Map your LED indices to the full set of stops in the static GTFS stop_times.txt for each route, not to a manually curated list.
- Use the existing `STOP_TO_STATION` mapping in process.py as the single source of truth. Any stop not in that mapping will be silently skipped — acceptable, but verify the coverage is complete for all SEQ lines.
- Accept that `current_stop_sequence` produces discrete jumps (LED off → LED on at next station), not smooth interpolation. This is correct behaviour for a station-position display.

**Phase:** Data pipeline + PCB layout coordination (LED physical placement must match stop sequence order).

---

### Moderate: VehiclePosition Entity Missing trip Descriptor

**What goes wrong:** Some VehiclePosition entities in the feed may lack a `trip` descriptor entirely (no `trip_id`, no `route_id`, no `direction_id`). The vehicle has a GPS position but cannot be attributed to any trip or route. Your pipeline cannot determine which line's LED row to use.

**Prevention:**
- Treat entities with no `trip` descriptor as unparseable. Log them and skip — do not attempt to infer route from GPS coordinates (this requires spatial map-matching against railway shapes, which is a significant engineering problem).
- This should be a small fraction of entities in practice. If it becomes large, it indicates a Translink backend issue worth reporting to their open data portal.

**Phase:** Data pipeline phase — handle the missing-descriptor case explicitly in parsing code.

---

## Sources

- [ESP32 Hardware Design Guidelines — Espressif Official](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32/pcb-layout-design.html)
- [Chaining 74HC595 and decoupling capacitors — Arduino Forum](https://forum.arduino.cc/t/chaining-74hc595-and-decoupling-capacitors/1354129)
- [74HC595 datasheet — Diodes Inc](https://www.diodes.com/assets/Datasheets/74HC595.pdf)
- [ESP32 Memory Fragmentation: Why Your Device Crashes After Days — Hubble Network Community](https://hubble.com/community/guides/esp32-memory-fragmentation-why-your-device-crashes-after-running-for-days/)
- [Long-Term Stability Challenges of 24/7 ESP32 IoT Deployments — Dev Journal](https://earezki.com/ai-news/2026-03-30-what-actually-happens-when-you-leave-an-esp32-running24-7/)
- [Memory leak while periodically turning on/off WiFi — arduino-esp32 GitHub Issue #5990](https://github.com/espressif/arduino-esp32/issues/5990)
- [MQTT reconnect hangs on ESP32 — PubSubClient GitHub Issue #624](https://github.com/knolleary/pubsubclient/issues/624)
- [Reliable WiFi and MQTT reconnection — ESP32 Forum](https://esp32.com/viewtopic.php?t=16109)
- [How data gaps affect realtime feeds — Google Transit Partners Help](https://support.google.com/transitpartners/answer/10104663?hl=en)
- [Vehicle Positions — GTFS Realtime Reference](https://gtfs.org/documentation/realtime/feed-entities/vehicle-positions/)
- [GTFS-RT Vehicle Position Accuracy — arXiv 2025](https://arxiv.org/html/2506.06479v1)
- [Translink GTFS-RT Vehicle Positions — Queensland Government Open Data](https://www.data.qld.gov.au/dataset/translink-real-time-data/resource/d92375b5-a291-49cc-aae8-4a7180d7984f)
- [PCB Trace Width vs Current — MCL PCB](https://www.mclpcb.com/blog/pcb-trace-width-vs-current-table/)
- [SPI speed for 74HC595 shift registers — Arduino Forum](https://forum.arduino.cc/t/spi-speed-for-74hc595-and-74hc165-shift-registers/407985)
- [Heap Memory Debugging — ESP-IDF Programming Guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/heap_debug.html)
- [Minimizing RAM Usage — ESP-IDF Programming Guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/performance/ram-usage.html)
