# Stack Research

**Project:** BNE PCB — Brisbane SEQ Train Position LED Display
**Researched:** 2026-04-22
**Overall confidence:** HIGH (core recommendations), MEDIUM (protobuf on-device)

---

## LED Type Recommendation

**Use 74HC595 shift registers driving discrete single-colour LEDs.**

The design has a fixed, static function: each LED maps to exactly one station on one train line, and the colour it displays is always the line colour (red, green, blue, teal, yellow, purple). This is a monochromatic-per-LED display, not a full-colour animation system. WS2812B is overkill.

### Why NOT WS2812B for this project

- WS2812B is an RGB LED — each chip contains three sub-LEDs (RGB) and a control IC. You would be paying for three channels of colour and an IC per LED when you only ever need one fixed colour.
- At 100–200 LEDs, each WS2812B in 5050 SMD package is a hand-soldering challenge. The chip is 5mm × 5mm with four pads tucked underneath/around it, thermally sensitive, and ESD-sensitive. Each unit fails as a hard data-chain break — one dead LED corrupts everything downstream.
- WS2812B requires a precision one-wire protocol with sub-microsecond timing (~800ns pulse widths). The ESP32's RMT peripheral handles this well, but it adds firmware complexity for no benefit when you only need on/off per station.
- ESP32 runs at 3.3V logic. WS2812B data input spec requires a minimum of ~3.5V HIGH for reliable recognition. This is marginal and often requires a level shifter, adding a component.
- Cost: WS2812B SMD LEDs are ~$0.10–0.30/unit in small quantities. Single-colour 3mm or 5mm through-hole or 0603 SMD LEDs are $0.01–0.05/unit. For 200 LEDs, that's a non-trivial PCB cost difference.

### Why 74HC595 + Discrete LEDs

- **PCB-friendly:** Standard 0603 SMD or 3mm through-hole LEDs are trivially solderable. Order the exact line colours (red, green, blue, teal, yellow, purple) — no RGB conversion needed.
- **Reliable chain:** 74HC595 is a plain shift register. Dead LED = dark LED. It does not break the data chain.
- **Simple firmware:** SPI or bit-bang shift-out. No timing-critical protocol, no RMT driver, no per-LED data frames.
- **3.3V compatible:** 74HC595 operates at 2V–6V VCC and accepts 3.3V logic inputs from ESP32 with no level shifter needed.
- **Scalable:** Daisy-chain shift registers. 3 GPIO pins (DATA, CLOCK, LATCH) control unlimited outputs. 200 LEDs = 25 daisy-chained 74HC595s (each controls 8 outputs), driven by 3 wires.
- **Current:** Each output sinks/sources up to ~35mA, plenty for an LED with a current-limiting resistor on the PCB.

### Practical PCB layout

Each 74HC595 controls 8 discrete LEDs. 200 LEDs needs 25 ICs. Arrange them in rows, one per train line or line segment. This maps cleanly to the existing station/line data structure where the Python pipeline already outputs a flat LED index array.

---

## ESP32 Firmware Framework

**Use Arduino framework with PlatformIO.**

### Recommendation: Arduino + PlatformIO (not bare Arduino IDE)

PlatformIO runs inside VS Code, manages dependencies via `platformio.ini`, and compiles the Arduino core for ESP32 targets. This gives you:

- Access to the enormous Arduino ESP32 library ecosystem (FastLED, PubSubClient, ArduinoJson, etc.)
- `platformio.ini` dependency management (no manual library installs)
- Much faster iteration than Arduino IDE
- Native VS Code tooling — debugging, IntelliSense, git integration

### Why NOT ESP-IDF

ESP-IDF is the right choice for production firmware with tight real-time requirements, custom power management, or Bluetooth stack work. This project does not need any of that. The firmware is: receive state → shift out bits → wait. The overhead of CMake, FreeRTOS task setup, and ESP-IDF's 25+ line "blink" equivalent is unjustified. ESP-IDF's ecosystem is also far smaller for hobby-grade libraries.

### Why NOT MicroPython

MicroPython is excellent for rapid prototyping but has real limitations for reliable WiFi + SPI at scale:

- Garbage collection pauses can corrupt SPI/I2C timing in tight loops.
- Library support for MQTT and advanced networking is thinner than Arduino.
- Flash/RAM overhead is higher; on an ESP32 with 520KB SRAM, MicroPython interpreter eats a large chunk.
- Most ESP32 WS2812B / shift register tutorials and libraries target Arduino C++.

### Arduino framework is fine here because

- The task is simple: receive a payload over WiFi/MQTT, parse it, write it to shift registers via SPI.
- No sub-millisecond real-time requirements — trains don't move that fast.
- The entire Arduino ESP32 community's WiFi, MQTT, and SPI documentation applies directly.
- FastLED (if you later want to experiment with addressable LEDs) targets Arduino specifically.

**Concrete setup:**
- Target board: `espressif32` (ESP32 DevKit or custom PCB with ESP32-WROOM-32)
- Framework: `arduino`
- Build tool: PlatformIO CLI or VS Code extension

---

## Communication Architecture

**Run the Python pipeline on a persistent companion device (Raspberry Pi or always-on server). Have it push LED state to the ESP32 via MQTT over WiFi.**

### Why NOT have the ESP32 fetch GTFS-RT directly

The existing Python pipeline already does exactly what the ESP32 would need to do — fetch protobuf, parse it, resolve station mappings, compute LED indices. Replicating all of that logic in C++ on the ESP32 is a significant engineering effort with no upside:

- The GTFS-RT protobuf schema is complex. `nanopb` (the embedded C protobuf library) requires compiling `.proto` definitions to `.pb.c/.pb.h` files and managing field descriptors. This works (there is an existing Hackster.io project doing exactly this for a NYC bus tracker with ESP-IDF), but it is fragile to TransLink API changes and hard to debug.
- The station/line mapping tables (`STOP_TO_STATION`, `STATIONS`, `LINES`) in `process.py` are ~300 lines of Python dicts. Porting and maintaining these in C++ is tedious and error-prone.
- ESP32 has no persistent storage for mapping tables (well, it has SPIFFS/LittleFS, but this adds another layer of complexity).
- If TransLink changes their protobuf schema or API endpoint, you fix Python — not firmware.

### Recommended architecture

```
TransLink GTFS-RT API (HTTPS + protobuf)
        |
        v
Python process.py (existing — runs on RPi/server, polls every 30s)
        |
        | Computes: List[int] of active LED indices (0..N-1)
        v
MQTT broker (Mosquitto on RPi, or a cloud broker like HiveMQ free tier)
        |
        | Topic: bne-pcb/led-state
        | Payload: compact binary or JSON array of active LED indices
        v
ESP32 firmware (subscribes to topic, shifts out LED state)
        |
        v
74HC595 shift registers → discrete LEDs
```

### Why MQTT over WebSocket or serial

- **MQTT vs serial:** Serial (UART) ties the ESP32 physically to the Raspberry Pi. MQTT over WiFi is wireless — the PCB can be wall-mounted anywhere in range of the network, not tethered by a USB cable.
- **MQTT vs WebSocket:** MQTT is purpose-built for embedded constrained clients. The `PubSubClient` library on Arduino/ESP32 is battle-tested and tiny. WebSocket adds HTTP upgrade handshake complexity for no benefit in a one-way push scenario.
- **MQTT vs raw HTTP polling from ESP32:** Polling means the ESP32 makes HTTP requests every N seconds. MQTT push means the server sends state when it changes. More efficient, lower latency, simpler ESP32 code.
- **MQTT vs UDP:** MQTT on top of TCP gives you guaranteed delivery without rolling your own reliability. For a display that shows train positions, a dropped packet is fine — the next update arrives in 30s — but MQTT's QoS 0 (fire and forget) is perfectly appropriate and has no overhead.

### MQTT payload design

The Python pipeline's `station_state` already produces a flat dict of `{station_num: set_of_lines}`. The easiest ESP32-friendly payload is a binary array of 200 bits (25 bytes) — one bit per LED, packed. The Python publisher converts `station_state` to this bitmask and publishes it. The ESP32 receives the 25-byte payload and clocks it directly into the 25 daisy-chained shift registers.

Alternatively, a JSON array of active LED indices (`[12, 45, 67]`) is human-readable and easy to debug during development, then optimise to binary later.

---

## Key Libraries

| Library | Language | Purpose | Why Chosen |
|---------|----------|---------|------------|
| **PubSubClient** (Nick O'Leary, v2.8+) | Arduino C++ | MQTT client on ESP32 | Widely used, stable, works with Mosquitto and HiveMQ. Minimal RAM footprint. |
| **ArduinoJson** (v7.x) | Arduino C++ | JSON payload parsing during development | Fast, zero-allocation mode, excellent ESP32 support. Use during debug phase before switching to binary payload. |
| **WiFi.h** (ESP32 Arduino core, built-in) | Arduino C++ | WiFi connection management | Part of ESP32 Arduino core — no additional install. |
| **SPI.h** (ESP32 Arduino core, built-in) | Arduino C++ | Clock data into 74HC595 shift registers | Hardware SPI is the right primitive for shift register chains. Much faster than bit-banging. |
| **Mosquitto** | Python/RPi | MQTT broker | Lightweight, runs on Raspberry Pi, free, battle-tested. `sudo apt install mosquitto`. |
| **paho-mqtt** (Python, v1.6+ or v2.x) | Python | MQTT publisher in Python pipeline | Official Eclipse MQTT Python client. Integrates with existing `process.py` loop with ~10 lines. |

### If you later switch to WS2812B (not recommended for this project)

| Library | Purpose | Notes |
|---------|---------|-------|
| **FastLED** (v3.7+) | Addressable LED control | Uses ESP32 RMT peripheral. Better than Adafruit NeoPixel for >33 LEDs (NeoPixel bit-bangs and breaks under FreeRTOS ticks above 33 LEDs). Largest ecosystem. |
| **NeoPixelBus** (Makuna) | Addressable LED control | Alternative; uses RMT or I2S. More correct than Adafruit NeoPixel on ESP32. Less community documentation than FastLED. |

---

## What NOT to Use

| Technology | Why Not |
|------------|---------|
| **WS2812B addressable LEDs** | Overkill for a monochromatic fixed-colour display. Each unit needs 3 colour channels, a timing-critical protocol, 3.3V→5V level shifting, and is a single-point-of-failure in the chain. Discrete LEDs + shift registers are cheaper, simpler, and more reliable for this use case. |
| **nanopb / protobuf on ESP32** | Requires compiling GTFS-RT `.proto` definitions to C, managing field descriptors, and maintaining station mapping tables in firmware. The Python pipeline already handles this correctly — don't replicate it in C++. |
| **MicroPython** | GC pauses can corrupt timing; thinner library ecosystem; higher RAM overhead; most community examples target Arduino C++. |
| **Bare Arduino IDE** | Dependency management is manual and fragile. PlatformIO supersedes it with `platformio.ini`, VS Code integration, and reproducible builds. |
| **ESP-IDF without Arduino layer** | Significant boilerplate for a simple state-display device. Reserve for projects needing BLE, custom power management, or sub-millisecond real-time control. |
| **ESP32 polling GTFS-RT directly** | Forces porting the entire Python pipeline (protobuf parsing, station mappings, route lookup) to C++. Any API change requires a firmware flash. Python pipeline is already correct — use it. |
| **WebSocket instead of MQTT** | Adds HTTP upgrade handshake complexity. MQTT with PubSubClient is simpler, purpose-built for embedded clients, and has better library support on Arduino/ESP32. |
| **Adafruit NeoPixel library on ESP32** | Bit-bangs the LED protocol in software. FreeRTOS timer interrupts corrupt the signal above ~33 LEDs. If using addressable LEDs at all, use FastLED or NeoPixelBus (both use RMT). |

---

## Sources

- [ESP32: FastLED vs NeoPixelBus vs NeoPixel — Jake's Blog](https://blog.ja-ke.tech/2019/06/02/neopixel-performance.html) (benchmarks, RMT vs bit-bang analysis)
- [ESP32 GTFS Bus Tracker — Hackster.io](https://hackster.io/soren-gilkey-johnson/esp32-gtfs-based-bus-tracker-for-the-m15-nyc-bus-line-3f3b7e) (direct GTFS-RT fetch on ESP32 with ESP-IDF — confirms it is possible but complex)
- [nanopb — Protocol Buffers for embedded](https://jpa.kapsi.fi/nanopb/) (embedded protobuf reference)
- [Arduino IDE vs ESP-IDF — Milan Achintha, Medium](https://milanachintha.medium.com/arduino-ide-vs-esp-idf-choosing-the-right-framework-for-esp32-development-14f2233ea45c)
- [ESP32 MQTT Publish Subscribe — Random Nerd Tutorials](https://randomnerdtutorials.com/esp32-mqtt-publish-subscribe-arduino-ide/)
- [74HC595 Shift Register with ESP32 — Circuit Digest](https://circuitdigest.com/microcontroller-projects/interfacing-esp32-with-74hc595-for-7-segment-display)
- [Addressable RGB LEDs design overview — Circuit Cellar](https://circuitcellar.com/research-design-hub/addressable-rgb-leds/)
- [WS2812B hardware notes — Soldered Documentation](https://soldered.com/documentation/ws2812b/hardware/)
