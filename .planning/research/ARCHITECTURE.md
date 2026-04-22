# Architecture Research

**Project:** BNE PCB — Real-time SEQ train position LED map
**Researched:** 2026-04-22
**Overall confidence:** HIGH (verified against ESP32 forum, official Espressif docs, paho-mqtt docs)

---

## Communication Pattern

**Recommendation: MQTT with Mosquitto on a Raspberry Pi (or the dev machine), QoS 0, retained.**

### Why MQTT beats the alternatives

| Pattern | Latency | Complexity | Reconnect handling | Verdict |
|---------|---------|------------|-------------------|---------|
| MQTT (QoS 0, local broker) | ~11 ms LAN | Low | Built into client | **Use this** |
| WebSocket | ~42 ms LAN | Medium — need WS server | Must implement manually | No |
| HTTP polling | 1–30 s interval | Low on Pi, wasteful on ESP32 | N/A, pull-only | No |
| USB serial | 0 ms | Zero infra | N/A, tethered | Only for dev bench |

Source: comparative performance study (ESP32-S3 + local broker, MQTT QoS 0 vs WebSocket, measured 11 ms vs 41 ms mean latency).

MQTT is purpose-built for exactly this: a Python process publishes state, a microcontroller subscribes, the broker handles delivery, and the `retain=True` flag means the ESP32 gets the current LED state immediately on reconnect without waiting for the next publish cycle.

### Topic design

One retained topic carries the full LED bitmask:

```
bne-pcb/led-state
```

The Python pipeline publishes to this topic every 30 s (matching your current `time.sleep(30)` poll interval). The ESP32 subscribes and re-renders on every message.

Do not use per-LED topics (e.g. `bne-pcb/led/42`). With 202 LEDs that is 202 separate messages, 202 subscription entries, and no atomicity — the display will show partial states during an update.

### Library choices

- **Python side:** `paho-mqtt` (PyPI). The standard; supports `retain=True`, binary payloads, and reconnect callbacks.
- **ESP32 side:** `espMqttClient` (Arduino library by Bert Melis). Prefer this over `PubSubClient` — it is non-blocking, fully MQTT 3.1.1 compliant, and handles reconnection without blocking the main loop. `PubSubClient.connect()` can block for 8+ seconds, which is unacceptable when the SPI transfer loop must keep running.

---

## Payload Design

**Recommendation: 26-byte raw binary bitmask. Not JSON.**

### Why binary, not JSON

Your LED state is a flat array of 202 on/off bits. That maps directly to 26 bytes (26 × 8 = 208 bits; 6 unused at the end).

JSON of 202 boolean fields is approximately 800–1000 bytes. It requires `ArduinoJson` allocation, heap fragmentation, and parsing time on the ESP32. None of those costs buy you anything here — the ESP32 does not need to log or display the payload; it needs to feed it directly into `SPI.transfer()`.

Binary is 26 bytes. No parsing. The byte array from MQTT maps 1:1 onto the shift register chain.

### Payload encoding (Python side)

```python
import struct

def encode_led_state(active_stations: dict) -> bytes:
    """
    active_stations: {station_num (int): set_of_lines}
    Returns 26 bytes representing 202 LEDs (indices from unique_stations.txt).
    """
    bits = bytearray(26)  # 208 bits, 202 used
    for station_num, lines in active_stations.items():
        for line_colour in lines:
            led_index = combo_to_index.get((station_num, line_colour))
            if led_index is not None:
                byte_pos = led_index // 8
                bit_pos  = led_index % 8
                bits[byte_pos] |= (1 << bit_pos)
    return bytes(bits)
```

Publish with `retain=True` so the ESP32 receives the current state immediately on connect:

```python
client.publish("bne-pcb/led-state", payload=encode_led_state(active), qos=0, retain=True)
```

### Payload decoding (ESP32 side)

```cpp
void onMqttMessage(const espMqttClientTypes::MessageProperties& props,
                   const char* topic, const uint8_t* payload, size_t len, ...) {
    if (len != 26) return;  // guard
    memcpy(ledBits, payload, 26);
    lastUpdateMs = millis();
    renderLeds();
}

void renderLeds() {
    // ledBits[0] is LED 0-7, ledBits[1] is LED 8-15, etc.
    // Shift out MSB-first; adjust bit order to match physical wiring.
    SPI.beginTransaction(SPISettings(8000000, MSBFIRST, SPI_MODE0));
    digitalWrite(LATCH_PIN, LOW);
    for (int i = 25; i >= 0; i--) {   // chip 0 is last in chain, shift in reverse
        SPI.transfer(ledBits[i]);
    }
    digitalWrite(LATCH_PIN, HIGH);
    SPI.endTransaction();
}
```

The byte-reversal (`i = 25` down to `0`) compensates for the fact that the first byte clocked in ends up at the far end of the daisy chain. Adjust direction based on how you physically label chip 0.

### Adding a timestamp for staleness detection

The 26-byte bitmask is the render payload. Separately, publish a heartbeat topic:

```
bne-pcb/last-update   (payload: uint32 unix timestamp, 4 bytes, retain=True)
```

The ESP32 does not subscribe to this topic — it tracks staleness locally with `millis()` (see Resilience Patterns).

---

## Shift Register Wiring

**202 LEDs requires 26 × 74HC595 chips daisy-chained. Drive via ESP32 hardware SPI (VSPI).**

### Component count

| Item | Count |
|------|-------|
| 74HC595 shift registers | 26 |
| Total LED outputs used | 202 |
| Unused outputs (last chip) | 6 |
| Control wires from ESP32 | 3 (MOSI, SCLK, latch GPIO) |

### VSPI default pin assignments (ESP32)

| Signal | ESP32 GPIO | 74HC595 pin | Notes |
|--------|-----------|-------------|-------|
| SCLK   | GPIO 18   | SRCLK (pin 11) — all chips shared | Shift register clock |
| MOSI   | GPIO 23   | SER (pin 14) — first chip only | Serial data in |
| LATCH  | GPIO 5    | RCLK (pin 12) — all chips shared | Storage register clock |
| MISO   | not used  | — | Omit |

MISO (GPIO 19) is unused; the 74HC595 is write-only. VSPI CS (GPIO 5) is repurposed as the latch — toggle it manually, do not use `SPI.begin(18, 19, 23, 5)` auto-CS mode.

### Daisy-chain wiring

```
ESP32 MOSI → chip 0 SER (pin 14)
chip 0 QH' (pin 9) → chip 1 SER (pin 14)
chip 1 QH' → chip 2 SER
...
chip 25 QH' → (end of chain, no connection)

ESP32 GPIO18 (SCLK) → ALL chips SRCLK (pin 11), bussed
ESP32 GPIO5  (LATCH)→ ALL chips RCLK  (pin 12), bussed
```

All chips share SRCLK and RCLK. Only the SER pin daisy-chains (QH' of one chip → SER of the next).

### Power and decoupling

Each 74HC595 draws up to 70 mA when all 8 outputs are high into LEDs. With 26 chips that is up to 1.8 A at 5 V (though in practice the train density means far fewer LEDs lit simultaneously). Run a dedicated 5 V rail for the LED array, not the ESP32's 3.3 V regulator.

- Place a 100 nF ceramic decoupling capacitor between VCC (pin 16) and GND (pin 8) on **every chip**, as close to the pin as possible.
- Pin 10 (SRCLR, shift register clear) → tie HIGH (5 V) permanently; pulling it LOW clears all shift registers.
- Pin 13 (OE, output enable, active LOW) → tie LOW (GND) permanently to enable outputs.

### Logic level

The ESP32 GPIOs are 3.3 V. The 74HC595 VCC is 5 V. The 74HC595 data sheet specifies V_IH = 0.7 × VCC = 3.5 V minimum for a 5 V supply — marginally above the 3.3 V output of the ESP32. This is a real compatibility risk at high clock speeds and long PCB traces.

Options (choose one):
1. **Run 74HC595 at 3.3 V** — reduces max output current slightly (LED brightness), eliminates level-shift problem entirely. The 74HC595 is specified 2 V–6 V VCC.
2. **Use a 74AHCT595** — AHCT variant accepts 3.3 V inputs on a 5 V supply (V_IH = 2.0 V). Drop-in replacement, same pinout.
3. **Use a level shifter** (e.g. 74HCT245 or TXS0108E) on the three SPI lines.

**Recommended:** Use 74AHCT595 at 5 V if you need maximum LED brightness. Use 74HC595 at 3.3 V if you are OK with slightly dimmer LEDs or are already current-limiting via resistors.

### Current limiting resistors

One resistor per LED output. For 3 mm or 5 mm standard LEDs at 5 V with ~10 mA:

```
R = (Vsupply - Vf) / I_led
  = (5 V - 2.0 V) / 0.010 A
  = 300 Ω  → use 330 Ω (standard value)
```

Adjust Vf for your LED colour (red ~2.0 V, green ~2.2 V, blue/white ~3.0–3.4 V).

### SPI clock speed

8 MHz is conservative and reliable for a PCB with 26 chips. At 8 MHz, clocking 26 bytes takes:

```
26 bytes × 8 bits × (1 / 8 MHz) = 26 µs
```

That is fast enough that the display refresh is imperceptible, and slow enough that signal integrity across the daisy chain is not a concern on a well-routed PCB. If you see data corruption, drop to 4 MHz.

---

## Resilience Patterns

### WiFi reconnection

Use the event-based pattern, not polling `WiFi.status()` in `loop()`.

```cpp
void onWifiDisconnect(WiFiEvent_t event, WiFiEventInfo_t info) {
    Serial.println("WiFi lost, reconnecting...");
    mqttClient.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

void onWifiConnect(WiFiEvent_t event, WiFiEventInfo_t info) {
    connectMqtt();
}

void setup() {
    WiFi.onEvent(onWifiDisconnect, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
    WiFi.onEvent(onWifiConnect,    ARDUINO_EVENT_WIFI_STA_GOT_IP);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}
```

Disable modem sleep immediately after connect to avoid packet loss on persistent TCP connections:

```cpp
#include "esp_wifi.h"
// In onWifiConnect, before connectMqtt():
esp_wifi_set_ps(WIFI_PS_NONE);
```

### MQTT reconnection

With `espMqttClient`, set a reconnect timer in `loop()`:

```cpp
unsigned long lastReconnectAttempt = 0;

void loop() {
    mqttClient.loop();

    if (!mqttClient.connected() && WiFi.isConnected()) {
        if (millis() - lastReconnectAttempt > 5000) {
            lastReconnectAttempt = millis();
            mqttClient.connect();
        }
    }
}
```

`espMqttClient.connect()` is non-blocking, unlike `PubSubClient`. The 5 s backoff prevents hammering the broker. Do not implement exponential backoff for this use case — the display should recover as fast as possible, and 5 s is already conservative for a local broker.

On successful reconnect, the broker delivers the retained `bne-pcb/led-state` message immediately, restoring the display without waiting for the next Python poll cycle.

### Stale data handling

Track when the last message arrived. If no update arrives within 3 × poll interval (90 s for a 30 s poll), clear the display or show a "stale" indicator.

```cpp
const unsigned long STALE_TIMEOUT_MS = 90000;
unsigned long lastUpdateMs = 0;
uint8_t ledBits[26] = {0};

void loop() {
    mqttClient.loop();

    if (lastUpdateMs > 0 && (millis() - lastUpdateMs > STALE_TIMEOUT_MS)) {
        memset(ledBits, 0, 26);  // clear all LEDs
        renderLeds();
        lastUpdateMs = 0;        // suppress repeated clears
    }
}
```

The `lastUpdateMs = 0` sentinel prevents re-clearing the already-blank display on every loop iteration.

### Watchdog

The ESP32 has a task watchdog (TWDT) enabled by default in ESP-IDF (Arduino wraps this). Ensure `loop()` runs fast enough to feed it — it will as long as you do not use blocking delays. With `espMqttClient` (non-blocking) and the SPI transfer taking ~26 µs, the loop runs freely.

If you add any blocking operations later, call `esp_task_wdt_reset()` explicitly.

---

## Broker Placement

**Recommendation: Mosquitto on the same machine running the Python pipeline (your laptop or a Pi), not cloud.**

This is a single-room display on a home LAN. Cloud adds:
- TLS overhead and certificate management
- Internet dependency (train display goes blank if your ISP drops)
- HiveMQ free tier limits (100 connections, no message expiry, throttled at 10 msg/s — fine for this use case, but unnecessary complexity)

Local Mosquitto:
```bash
sudo apt install mosquitto mosquitto-clients  # Pi/Debian
brew install mosquitto                         # macOS dev machine
```

Minimal config (`/etc/mosquitto/mosquitto.conf` or `~/.config/mosquitto/mosquitto.conf`):
```
listener 1883
allow_anonymous true
```

If the PCB is intended to run permanently unattended, put Mosquitto on a Raspberry Pi. If this is a desk display that lives on your LAN while your laptop is on, running Mosquitto on your laptop is fine during development — just start it with `mosquitto -v`.

The ESP32 connects to the broker by LAN IP. Assign the broker machine a static DHCP lease or static IP on your router.

---

## Build Order

Dependencies flow in one direction. Build in this sequence:

### Phase 1 — Python pipeline completion (no hardware needed)
The existing `process.py` already fetches, parses, and maps stops → station numbers. What is missing:

1. Wire `process.py`'s `get_active_stations()` output through `get_led.py`'s `combo_to_index` lookup to produce a `List[int]` of active LED indices.
2. Add `encode_led_state()` to pack indices into a 26-byte bitmask.
3. Add `paho-mqtt` publish to `bne-pcb/led-state` with `retain=True`.
4. Run the pipeline with a mock broker (`mosquitto -v`) and verify the payload looks correct using `mosquitto_sub -t 'bne-pcb/#' -v`.

This phase is entirely testable on your Mac with no hardware.

### Phase 2 — ESP32 MQTT subscriber (no PCB needed)
1. Flash the ESP32 with WiFi + `espMqttClient` subscription to `bne-pcb/led-state`.
2. In the MQTT message callback, print the received 26 bytes over Serial.
3. Verify byte count and bit patterns match what Python publishes.
4. Add the stale-data timeout and WiFi reconnect event handlers.
5. Test by killing and restarting Mosquitto — ESP32 should reconnect and restore state.

This phase only requires the ESP32 dev board and a USB cable.

### Phase 3 — Shift register bench prototype (breadboard)
1. Wire 2–3 × 74HC595 chips on a breadboard with a handful of LEDs.
2. Add the `SPI.transfer()` render loop targeting those chips.
3. Verify bit order — confirm LED index 0 lights the correct physical LED.
4. Measure voltage at the 74HC595 data inputs with a multimeter to confirm logic level compatibility.

Get the bit-order mapping right here before scaling to 26 chips. Document which byte index maps to which section of the map.

### Phase 4 — PCB design and full chain
1. Design PCB with all 26 × 74HC595 chips, resistors, and LED pads.
2. Keep SCLK and RCLK traces short and equal-length between chips.
3. Place 100 nF decoupling caps on every chip.
4. Manufacture and assemble.
5. Test by writing a sweep pattern (bits 0–201 cycling) before connecting to live MQTT data.

### Phase 5 — Integration and enclosure
1. Connect live Python pipeline → Mosquitto → ESP32 → PCB.
2. Tune the 30 s poll interval if real-time feel needs improvement (TransLink GTFS-RT updates every 15–30 s anyway, so polling faster than 15 s has no benefit).
3. Mount in enclosure.

---

## Summary of Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Communication | MQTT QoS 0, retain=True | Low latency, broker handles reconnect delivery |
| Broker location | Local Mosquitto | No cloud dependency, sub-millisecond LAN latency |
| MQTT library (ESP32) | espMqttClient | Non-blocking; PubSubClient blocks 8+ s on connect |
| MQTT library (Python) | paho-mqtt | Standard; supports binary payloads and retain flag |
| Payload format | 26-byte binary bitmask | Direct SPI feed, zero parsing, minimal bandwidth |
| Shift register | 74AHCT595 × 26 | 5 V output, 3.3 V-compatible input, drop-in 74HC595 replacement |
| SPI interface | ESP32 VSPI, GPIO 18/23/5 | Hardware SPI, 8 MHz, 26 µs per full refresh |
| WiFi reconnect | Event-based callbacks | Immediate response, no polling overhead |
| Stale data | 90 s timeout → clear LEDs | 3× poll interval; retained message restores on reconnect |
