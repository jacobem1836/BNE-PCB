# Features Research

**Domain:** Physical LED PCB transit tracker (bare board, ESP32, real-time GTFS-RT)
**Researched:** 2026-04-22
**Reference projects:** TrainTrackr (commercial), MBTA LED Map (egalletta/mbta-led-map), DIY departure boards

---

## Table Stakes

Features that any real-time train position display needs. Missing = broken or frustrating.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Train position → LED on | Core purpose | Low | Already implemented in processoptions.py |
| Direction-aware LEDs | Inbound and outbound are fundamentally different pieces of info | Low | Two rows per line; currently undone per PROJECT.md |
| Auto-reconnect WiFi | Power cycling must not require manual intervention | Low | Standard ESP32 pattern |
| Retain last known state on failed poll | Dark board during 30s transient API hiccup is worse than stale data | Low | Keep led_state until successful update |
| Brightness control | LED arrays at full brightness are hostile at night, especially on a desk/wall | Low | PWM via ESP32; TrainTrackr added this in 2020 and it's now expected |
| On/off schedule (night mode) | Don't have a glowing board at 3am | Low | Configurable start/end time; TrainTrackr calls this Night Mode |
| WiFi connectivity indicator | Without it you can't tell if the board is live or frozen | Very Low | Single dedicated LED or a reserved LED position; blink pattern is conventional on ESP32 IoT devices |
| Data freshness indicator | Without it you can't distinguish "no trains" from "API down" | Low | See LED States section |

---

## Differentiators

Features that make this build stand apart from bare on/off displays. Not expected — but meaningfully better.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| IN_TRANSIT_TO vs STOPPED_AT visual distinction | GTFS-RT provides `current_status` enum — use it. A train at the platform vs moving to the next stop are different states | Medium | Blink = in transit, solid = stopped/at platform. The MBTA map lumps both together; this is a real differentiator |
| Per-line enable/disable | Some lines run infrequently (Doomben/Purple, Shorncliffe branch). Disabling them cleans up the display | Low | Toggle per colour; useful for off-peak hours when a line isn't running |
| Graceful degradation on stale data | Fade or pulse the whole board when the last successful poll is older than N minutes, rather than showing confidently wrong data | Medium | Requires tracking last-successful-update timestamp; meaningful for a display you glance at |
| Accurate "approaching" (INCOMING_AT) state | GTFS-RT has three statuses. INCOMING_AT is distinct from IN_TRANSIT_TO — train is about to stop. Worth a third visual state if feasible | Medium | Only matters if TransLink actually populates INCOMING_AT; needs empirical check |

---

## LED States

### Recommended State Set

Three states are justified by data available from GTFS-RT. Four would be ideal but requires confirming TransLink populates INCOMING_AT.

| State | Visual Behaviour | Meaning | Data Source |
|-------|-----------------|---------|-------------|
| OFF | Dark | No train on this line at this station | Default |
| SOLID ON | Steady full brightness | Train stopped at / departed from this station (`STOPPED_AT`) | `current_status == STOPPED_AT` |
| SLOW BLINK | ~1 Hz, 50% duty | Train is moving toward this station — it is the next stop (`IN_TRANSIT_TO`) | `current_status == IN_TRANSIT_TO` |
| FAST BLINK (optional) | ~4 Hz | Train is about to arrive (`INCOMING_AT`) | `current_status == INCOMING_AT` — verify TransLink populates this |

### System / Status States

These apply to the whole board or a dedicated status LED, not individual train LEDs:

| State | Visual Behaviour | Meaning |
|-------|-----------------|---------|
| WiFi connecting | Single status LED blinking fast | Boot / reconnecting |
| WiFi connected, data fresh | Status LED steady | Normal operation |
| WiFi connected, data stale (>2 min) | All train LEDs at 20% brightness or pulsing slowly | Poll succeeded but data is old (TransLink feed timestamp check) |
| WiFi lost | Status LED off or all train LEDs off | Cannot reach API |
| API error (non-200) | Status LED blink pattern distinct from WiFi loss | API reachable but returning errors |

### Rationale for Blink = In Transit, Solid = Stopped

This maps to real-world intuition: a solid LED feels "parked," a blinking one feels "moving." TrainTrackr uses solid-only (no blinking); the MBTA map uses solid-only. The blinking-for-moving convention is used in network status LEDs, model railway signals, and aviation lighting — it reads naturally without a legend. Solid = there, blink = coming.

### Why Not More States

Bare PCBs with discrete LEDs can only do on/off per LED unless driven by PWM (possible with WS2812B addressable LEDs or a PWM driver). If the LED type is WS2812B (addressable), brightness levels are free. If discrete with shift registers, only on/off is possible without additional circuitry — in that case, use on/off + blink only and drop the fade/dim states.

**Decision dependency:** LED type (WS2812B vs discrete) must be locked before finalising state machine. This is an open decision in PROJECT.md.

---

## Anti-Features

Things to deliberately not build for this use case.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| Web dashboard / configuration UI | This is a bare PCB, not a product. A web config panel adds firmware complexity for a device with one user | Hard-code config in firmware or use a simple config file over serial |
| Mobile app | Same reason. Personal device. | |
| User accounts / cloud sync | TrainTrackr needs this because it's a product. You are not selling this. | Store config in ESP32 NVS (non-volatile storage) |
| Per-train LED (tracking individual vehicles) | The board has one LED per station per direction, not one per train. The design is network overview, not individual vehicle tracking | The current approach (station presence) is correct |
| Alert / notification LEDs for delays | Delays in SEQ rail are common and the GTFS-RT feed may or may not carry reliable alert data. Adds complexity with unclear payoff for a glance display | If desired, implement as a separate single-colour LED strip across the top, not per-station |
| Scrolling text or secondary display | The value proposition is glanceable LEDs. Adding a screen redefines the product. | |
| OTA firmware updates | Adds non-trivial security surface and complexity. One user, one device — flash over USB when needed. | |
| Schedule data (arrival times) | Requires combining GTFS-RT vehicle positions with GTFS static stop_times. High complexity, not glanceable on LEDs. | |
| Audio | Out of scope per PROJECT.md. |  |

---

## Feature Dependencies

```
Direction-aware LEDs → finalise LED type
LED States (blink/solid) → finalise LED type (WS2812B enables PWM for free; discrete needs PWM driver)
Data stale detection → track last-successful-poll timestamp in firmware
Night mode → brightness control (which requires addressable LEDs or a global PWM channel)
Per-line enable/disable → direction-aware LED mapping complete
```

---

## MVP Recommendation

Build in this order:

1. Direction-aware solid-on/off LEDs — fulfils the core premise
2. WiFi status indicator — single LED, tells you the board is live
3. Data stale detection — dim or blink all LEDs when feed is >2 min old
4. Brightness control + night mode schedule — makes it liveable as a permanent display
5. STOPPED_AT vs IN_TRANSIT_TO visual distinction — only after LED type is confirmed capable of it

Defer:
- INCOMING_AT state — verify TransLink populates it first (empirical, not assumed)
- Per-line enable/disable — useful but low priority; implement after core is stable

---

## Sources

- TrainTrackr product and blog (traintrackr.io) — Night Mode, brightness controls, commercial feature baseline
- MBTA LED Map (github.com/egalletta/mbta-led-map) — binary on/off approach, future blink plans for alerts
- GTFS-RT Vehicle Positions spec (gtfs.org) — STOPPED_AT / IN_TRANSIT_TO / INCOMING_AT enum values, feed timestamp fields
- Hacker News discussion on TrainTrackr (news.ycombinator.com/item?id=46676061) — user expectations, decorative value vs functional value
- ESPHome status_led component (esphome.io) — ESP32 LED blink conventions for WiFi and error states
- Existing BNE PCB codebase (processoptions.py) — confirms feed is polled, current_status not yet used
