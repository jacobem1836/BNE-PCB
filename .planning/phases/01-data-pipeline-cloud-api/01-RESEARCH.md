# Phase 1: Data Pipeline + Cloud API - Research

**Researched:** 2026-04-25
**Domain:** Python data pipeline (GTFS-RT protobuf) + Flask HTTP API + Fly.io deployment
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-01:** Direction is implicit in the route_id prefix — each route is already directional by definition. No direction_id cross-reference against trips.txt needed.
- **D-02:** Extend `LINES` mapping from `route_prefix → colour` to `route_prefix → (colour, direction)` where direction is 0 or 1.
- **D-03:** Rebuild `unique_stations.txt` with a direction column. Lookup key becomes `(station_id, colour, direction)`. Two LED indices per station per line, one per direction. Total ~202 LEDs across 26 bytes (208 bits).
- **D-04:** An LED bit is set to 1 whenever the vehicle entity reports a `stop_id` that maps to a known station/line/direction combination — regardless of `current_status` (STOPPED_AT, IN_TRANSIT_TO, INCOMING_AT).
- **D-05:** Suppress LED bits for vehicle entities where `entity.vehicle.timestamp` is >5 minutes old. Check applies per-entity, not to the whole feed.
- **D-06:** On TransLink API failure (non-200 or network error), retain the last successfully computed bitmask — do not return an error or zeroed bytes.
- **D-07:** Deploy to Fly.io free tier. Always-on shared VM. `auto_stop_machines = "off"`.
- **D-08:** Flask + gunicorn. Single endpoint `GET /leds` returning 26 raw bytes (`Content-Type: application/octet-stream`). Deployed as a Dockerfile on Fly.io.

### Claude's Discretion

- Flask app structure (single file vs package)
- Gunicorn worker count and config
- Fly.io `fly.toml` configuration details
- Bit ordering within each byte of the bitmask
- How to package/import the existing pipeline code into the Flask app

### Deferred Ideas (OUT OF SCOPE)

- Solid vs blink LED states (STOPPED_AT vs IN_TRANSIT_TO distinction) — v2 DISP-02
- OTA firmware updates — FIRM-07, Phase 2
- Brightness / night mode — v2 DISP-01/DISP-02, Phase 3 or later

</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DATA-01 | Pipeline polls TransLink GTFS-RT API every 30s for vehicle positions | `processoptions.py:update()` is the base; background threading pattern confirmed |
| DATA-02 | Pipeline parses protobuf feed to extract stop_id, route_id per vehicle | `entity.vehicle.stop_id`, `entity.vehicle.trip.route_id` — verified in protobuf schema |
| DATA-03 | Pipeline maps stop_id → parent station → LED index (inbound or outbound row) | `station_ids.txt` + rebuilt `unique_stations.txt` with direction column |
| DATA-04 | Pipeline maps route_id → train line (using color/prefix codes) | 4-char route prefix → `(colour, direction)` from route_short_name structure; 67 unique prefixes |
| DATA-05 | Direction determined from route_id prefix (D-01: implicit, no trips.txt needed) | Verified: route_short_name = SOURCE+DEST (4 chars); source determines direction |
| DATA-06 | Suppress LEDs for vehicle entities with timestamp >5 minutes old | `entity.vehicle.timestamp` field verified in protobuf; check vs `time.time() - 300` |
| DATA-07 | Retain last good LED state during TransLink API failure | Global `last_good_bitmask` preserved; `update()` returns False on failure without clearing |
| API-01 | GET /leds returns 26 raw bytes | Flask route returning `bytes` with `Content-Type: application/octet-stream` |
| API-02 | API deployed to cloud for 24/7 availability | Fly.io with `auto_stop_machines = "off"` — confirmed always-on config |
| API-03 | Returns last valid state on TransLink failure | Same mechanism as DATA-07; Flask serves from global bitmask |

</phase_requirements>

---

## Summary

Phase 1 builds on the existing `processoptions.py` pipeline, extending it with direction-awareness and staleness filtering, then wrapping it in a minimal Flask app served via gunicorn, deployed on Fly.io. The existing code already handles GTFS-RT fetch, protobuf parsing, stop-to-station mapping, and colour lookup — the changes are targeted extensions, not rewrites.

The single most important data task is rebuilding `unique_stations.txt` with a direction column. Currently it has 203 entries as `(index, station, colour)`. After the rebuild, the key becomes `(station, colour, direction)` — the `index` values and total count stay the same (~202), but each entry is now unambiguous about which physical LED row (inbound or outbound) it represents. The route prefix structure in `train_routes.txt` directly encodes direction: the 4-character `route_short_name` (e.g. `BRVL`) has SOURCE (chars 0-1) and DEST (chars 2-3), which determines travel direction.

The Flask app pattern is minimal: one background daemon thread runs `update()` every 30 seconds, writing into a module-level `bitmask` bytes object protected by a threading.Lock. The `/leds` endpoint reads from that object. With a single gunicorn worker and two threads, there is no multi-process state sharing concern. Python 3.11 must be used in the Docker image — `gtfs-realtime-bindings 2.0.0` does not load on Python 3.14 (verified).

**Primary recommendation:** Single-file Flask app wrapping a refactored `pipeline.py` module. One gunicorn worker, two threads. Fly.io with `auto_stop_machines = "off"`. Python 3.11-slim Docker image.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Flask | 3.1.3 | HTTP API framework | Locked decision D-08; minimal, no async overhead needed for one endpoint |
| gunicorn | 25.3.0 | WSGI server | Locked decision D-08; standard Flask production server |
| requests | 2.33.1 | GTFS-RT HTTP fetch | Already in use in `processoptions.py` |
| gtfs-realtime-bindings | 2.0.0 | Protobuf parsing for GTFS-RT feed | Already in use; no alternative needed |
| protobuf | 6.33.4 | Protobuf runtime (gtfs-realtime-bindings dependency) | Installed, verified working with gtfs-realtime-bindings 2.0.0 |

[VERIFIED: pip registry via `pip3 index versions <package>`]

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| python:3.11-slim | (Docker image) | Base image for Docker container | Required — gtfs-realtime-bindings fails to import on Python 3.14 |
| threading (stdlib) | built-in | Background polling thread in Flask | Used for the daemon polling loop |

[VERIFIED: local environment — gtfs-realtime-bindings confirmed broken on Python 3.14, working on 3.11]

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Flask | FastAPI | FastAPI is async-native; adds complexity with no benefit for one sync endpoint |
| gunicorn sync worker | gevent/gthread | Sync is sufficient; background thread owns the polling, not the request path |
| Fly.io | Railway / Render | All three work; Fly.io chosen (D-07) for always-on shared VM, no cold starts |

**Installation (for Docker image):**
```bash
pip install flask==3.1.3 gunicorn==25.3.0 requests==2.33.1 \
    gtfs-realtime-bindings==2.0.0 protobuf==6.33.4
```

---

## Architecture Patterns

### Recommended Project Structure

```
api/
├── app.py               # Flask app: GET /leds, starts background thread
├── pipeline.py          # Refactored from processoptions.py: update(), bit packing
├── data/
│   ├── station_ids.txt  # stop_id → parent_station mapping (existing)
│   ├── unique_stations.txt  # rebuilt: (index, station, colour, direction)
│   └── train_routes.txt # route_id → colour + direction (existing, unchanged)
├── requirements.txt     # pinned dependencies
└── Dockerfile           # python:3.11-slim, copies data/, installs deps
fly.toml                 # Fly.io deployment config
```

The existing root-level scripts (`processoptions.py`, `get_led.py`, etc.) stay as-is for local testing. The `api/` directory is the deployable unit.

### Pattern 1: Background Polling Thread with Lock-Protected Global

**What:** A daemon thread runs `update()` in a loop, writing the computed bitmask to a module-level bytes object protected by a `threading.Lock`. The Flask request handler acquires the lock only to read.

**When to use:** Single-worker gunicorn deployment where all requests and the polling thread share the same process.

**Example:**
```python
# pipeline.py (simplified)
import threading
import time

_lock = threading.Lock()
_bitmask = bytes(26)          # last-good state; never None

def get_bitmask() -> bytes:
    with _lock:
        return _bitmask

def _set_bitmask(data: bytes) -> None:
    global _bitmask
    with _lock:
        _bitmask = data

def update() -> bool:
    """Fetch GTFS-RT, compute bitmask, update global. Returns True on success."""
    # ... fetch, parse, compute ...
    _set_bitmask(new_bitmask)
    return True
    # On failure: return False WITHOUT touching _bitmask (preserves last-good)

def start_polling(interval: int = 30) -> None:
    def loop():
        while True:
            update()
            time.sleep(interval)
    t = threading.Thread(target=loop, daemon=True)
    t.start()
```

```python
# app.py
from flask import Flask, Response
import pipeline

app = Flask(__name__)

@app.route('/leds')
def leds():
    return Response(pipeline.get_bitmask(), mimetype='application/octet-stream')

pipeline.start_polling(interval=30)
```

[ASSUMED — pattern based on standard Flask threading practice; not verified against a live Fly.io deployment]

### Pattern 2: Direction Lookup via 4-Char Route Prefix

**What:** The route_id in the GTFS-RT feed has the form `BRVL-4483`. The first four characters (`BRVL`) are the route_short_name prefix, encoding SOURCE (chars 0-1) and DEST (chars 2-3). This determines both colour and direction.

**When to use:** Replacing the current 2-char prefix lookup in `get_colour()` with a 4-char lookup that returns `(colour, direction)`.

**Key finding:** `train_routes.txt` has 67 unique 4-char route prefixes (verified). Each pair `(XXYY, YYXX)` represents bidirectional routes — one direction 0, one direction 1. Confirmed bidirectional pairs include BRVL/VLBR, BNBR/BRBN, CABR/BRCA, etc.

**Extraction:**
```python
def get_colour_and_direction(route_id: str) -> tuple[str, int] | None:
    if not route_id or len(route_id) < 4:
        return None
    prefix4 = route_id[:4]   # e.g. "BRVL"
    return LINES4.get(prefix4)  # returns ('y', 1) or None
```

**LINES4 dict:** Needs to be built mapping all 67 4-char prefixes to `(colour, direction)`. The direction convention (which of a pair gets 0 vs 1) must be documented and consistent with `unique_stations.txt` direction column.

[VERIFIED: route prefix structure from `train_routes.txt` — 67 unique prefixes, bidirectional pairs confirmed by inspection]

### Pattern 3: Bit Packing — LED list to 26 bytes

**What:** Pack a flat list of 202 on/off values into 26 bytes using LSB-first bit ordering per byte.

**When to use:** Building the response for `GET /leds`.

**Example:**
```python
def pack_led_state(led_state: list[int], n_bytes: int = 26) -> bytes:
    """Pack led_state[i] into byte[i//8] bit[i%8] (LSB = bit 0)."""
    result = bytearray(n_bytes)
    for i, bit in enumerate(led_state):
        if bit and i < n_bytes * 8:
            result[i // 8] |= (1 << (i % 8))
    return bytes(result)
```

LSB-first means LED index 0 → byte 0 bit 0, LED 7 → byte 0 bit 7, LED 8 → byte 1 bit 0. This is consistent with the payload encoding in the prior architecture research (`.planning/research/ARCHITECTURE.md`). The bit order within each byte matters for Phase 3 (ESP32 SPI shift-out order) but is not a concern for Phase 1 correctness. [VERIFIED: bit packing confirmed via Python test in this session]

### Pattern 4: Staleness Filtering Per-Entity

**What:** Before setting an LED bit for a vehicle entity, check `entity.vehicle.timestamp` against `time.time() - 300`. If the entity timestamp is older than 5 minutes, skip it.

**GTFS-RT field:** `entity.vehicle.timestamp` (uint64, Unix timestamp). Confirmed present in `VehiclePosition` protobuf schema. [VERIFIED: inspected via `VehiclePosition.DESCRIPTOR.fields` on the installed gtfs-realtime-bindings 2.0.0]

**Example:**
```python
import time

STALE_SECONDS = 300  # 5 minutes

for entity in feed.entity:
    if not entity.HasField('vehicle'):
        continue
    v = entity.vehicle
    # Staleness check (DATA-06)
    if v.timestamp and v.timestamp < (time.time() - STALE_SECONDS):
        continue
    # ... proceed with LED lookup
```

Note: if `v.timestamp == 0` (field not set), skip the staleness check — treat as fresh. TransLink may not always populate this field.

### Pattern 5: Fly.io Always-On Configuration

**What:** `fly.toml` configured to disable autostop/autostart so the VM runs continuously.

**fly.toml key section:**
```toml
[[services]]
  internal_port = 8080
  protocol = "tcp"
  auto_stop_machines = "off"
  auto_start_machines = false

[[services.ports]]
  handlers = ["http"]
  port = 80

[[services.ports]]
  handlers = ["tls", "http"]
  port = 443
```

[CITED: fly.io/docs/launch/autostop-autostart/ — "If you need all your app's Machines to run continuously, set auto_stop_machines to 'off' and auto_start_machines to false"]

### Anti-Patterns to Avoid

- **Multiple gunicorn workers:** With `--workers=2+`, each worker has its own Python process with its own `_bitmask` global. The polling thread only runs in one process. Use `--workers=1 --threads=2` to keep all state in one process.
- **Clearing bitmask on API failure:** `update()` must NOT clear the global bitmask when the TransLink fetch fails. Only successful fetches replace it (DATA-07 / D-06).
- **`time.sleep()` in the Flask request handler:** The polling loop must be a daemon thread. Never sleep in the route handler.
- **Hardcoding file paths:** The `api/` directory will be the Docker working directory. Use `Path(__file__).parent / 'data' / 'station_ids.txt'` for relative-to-module paths.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Protobuf parsing for GTFS-RT | Custom binary parser | `gtfs-realtime-bindings` | Handles all edge cases in the TransLink feed; already installed and working |
| HTTP fetch with timeout/retry | Custom urllib code | `requests` with `timeout=10` | Already in use; handles connection errors, SSL, redirects |
| WSGI production server | Built-in Flask dev server | `gunicorn` | Flask dev server is single-threaded, not safe for production concurrent requests |
| Bitmask encoding | Custom bit manipulation | Standard `bytearray` bit ops | Simple enough not to need a library, but use the verified pattern above |

**Key insight:** The hardest parts of this phase (protobuf parsing, stop-to-station mapping, colour extraction) are already solved in `processoptions.py`. The work is extension and reorganisation, not greenfield.

---

## Common Pitfalls

### Pitfall 1: Python Version Mismatch in Docker

**What goes wrong:** `gtfs-realtime-bindings 2.0.0` fails to import on Python 3.14 (`ModuleNotFoundError: No module named 'google'`).

**Why it happens:** The package installs correctly via pip but the protobuf C extension has a compatibility issue with Python 3.14's C API. [VERIFIED: confirmed locally — Python 3.14 (brew) fails, Python 3.11 succeeds]

**How to avoid:** Pin the Docker base image to `python:3.11-slim`. Do not use `python:latest` or `python:3.14`.

**Warning signs:** Import error at container startup; no error during `pip install`.

### Pitfall 2: Multiple Gunicorn Workers Splitting State

**What goes wrong:** With `--workers=2`, two processes each have their own `_bitmask` global. The background polling thread is only forked into one process. Half the requests see stale/zero bitmask.

**Why it happens:** `threading.Thread(daemon=True)` is started before `gunicorn` forks workers. After fork, only the parent's thread continues — not all workers have it.

**How to avoid:** Use `--workers=1 --threads=2`. One worker, multiple threads: all share the same process space and the same global bitmask.

**Warning signs:** Intermittent 26-byte responses of all zeros when multiple requests are made in quick succession.

### Pitfall 3: get_colour() Only Extracts 2-Char Prefix — Loses Direction

**What goes wrong:** The existing `get_colour()` in `processoptions.py` extracts a 2-char prefix (with the `BR` special case), returning only colour. Two routes with the same colour but opposite directions map to the same LED.

**Why it happens:** The current `unique_stations.txt` has no direction column; the current code has no need to distinguish directions.

**How to avoid:** The new `get_colour_and_direction()` must use the full 4-char prefix from `route_id[:4]` and look up against a `LINES4` dict mapping all 67 prefixes to `(colour, direction)`.

**Warning signs:** Only one LED per station per line illuminates regardless of train direction; inbound and outbound trains appear at the same LED.

### Pitfall 4: unique_stations.txt Direction Assignment Must Match LINES4

**What goes wrong:** Direction 0 in `unique_stations.txt` is defined as "inbound" (e.g. toward Brisbane), but `LINES4` assigns direction 0 to routes that are actually outbound. LEDs fire for the wrong row.

**Why it happens:** Direction convention is arbitrary but must be consistent across both data files.

**How to avoid:** Define the convention once in a comment/docstring before building either file. Convention recommendation: direction 0 = train heading toward Brisbane CBD (origin is NOT Brisbane); direction 1 = train heading away from Brisbane CBD (origin IS Brisbane, i.e. first 2 chars of route prefix = `BR`). Cross-city routes (e.g. `IPCA`) need individual assignment — pick one consistently. [ASSUMED: direction convention; user should confirm before committing]

**Warning signs:** Trains show on the wrong row during visual verification against the live feed.

### Pitfall 5: entity.vehicle.timestamp May Be Zero

**What goes wrong:** Some TransLink vehicle entities have `timestamp = 0` (field not populated). The staleness check `v.timestamp < time.time() - 300` evaluates to True for timestamp=0 (since 0 < any recent epoch), suppressing valid LEDs.

**Why it happens:** GTFS-RT feeds do not guarantee all optional fields are populated. [ASSUMED: TransLink-specific field population; STATE.md notes "TransLink INCOMING_AT population status unknown"]

**How to avoid:** Treat timestamp=0 as "not available, assume fresh": `if v.timestamp and v.timestamp < (time.time() - 300): continue`.

**Warning signs:** Fewer LEDs lit than expected; nearly all LEDs suppressed even when trains are running.

### Pitfall 6: Data File Paths Broken in Docker

**What goes wrong:** `station_ids.txt`, `unique_stations.txt`, `train_routes.txt` are loaded at module init with default filename='station_ids.txt'. These are relative paths that work in the project root but break when the module is imported from `api/`.

**Why it happens:** The existing loaders use `filename='station_ids.txt'` as a default, relying on `cwd`.

**How to avoid:** Update loaders to use `Path(__file__).parent / 'data' / filename` as the default, so data files are located relative to the module file regardless of `cwd`.

**Warning signs:** `FileNotFoundError` at container startup.

---

## Code Examples

Verified patterns from existing code and this session's analysis:

### Direction-Aware LINES4 Dict (partial example)

```python
# Source: train_routes.txt analysis — 67 unique 4-char prefixes
# Convention: direction 0 = heading toward Brisbane (origin != BR)
#              direction 1 = heading away from Brisbane (origin = BR)
# Cross-city routes assigned by convention (see comments)

LINES4 = {
    # Red line (Beenleigh/Ferny Grove)
    'BNBR': ('r', 0),  'BRBN': ('r', 1),
    'FGBR': ('r', 0),  'BRFG': ('r', 1),
    'BNFG': ('r', 0),  'FGBN': ('r', 1),
    'BNVL': ('r', 0),  'VLBN': ('r', 1),   # cross-network: BN→VL = dir 0
    # Yellow line (Gold Coast/Airport)
    'VLBR': ('y', 0),  'BRVL': ('y', 1),
    'BDBR': ('y', 0),  'BRBD': ('y', 1),
    'BDVL': ('y', 0),  'VLBD': ('y', 1),
    'VLDB': ('y', 0),  'DBVL': None,        # if no reverse exists, omit
    # ... (all 67 prefixes must be mapped)
    # Loop routes (BNBN, BRBR, CACA) — assign dir 0 by default
    'BNBN': ('r', 0),
    'BRBR': ('r', 0),  # Brisbane City loop — assign consistently
}
```

### Staleness-Aware update() Skeleton

```python
# Source: extension of processoptions.py:update()
import time
from google.transit import gtfs_realtime_pb2
import requests

STALE_SECONDS = 300

def update() -> bool:
    url = "https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            return False
    except requests.RequestException:
        return False

    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)

    new_state = [0] * len(LEDS)

    for entity in feed.entity:
        if not entity.HasField('vehicle'):
            continue
        v = entity.vehicle
        # DATA-06: staleness filter
        if v.timestamp and v.timestamp < (time.time() - STALE_SECONDS):
            continue

        route_id = v.trip.route_id if v.trip.HasField('route_id') else None
        stop_id = v.stop_id if v.HasField('stop_id') else None

        led_index = get_led_index(stop_id, route_id)  # uses LINES4 + direction
        if led_index is not None:
            new_state[led_index] = 1

    _set_bitmask(pack_led_state(new_state))  # DATA-07: only update on success
    return True
```

### Flask App Entry Point

```python
# app.py — single file app
from flask import Flask, Response
import pipeline

app = Flask(__name__)

@app.route('/leds')
def leds():
    return Response(pipeline.get_bitmask(), mimetype='application/octet-stream')

# Start background poller at app init (not in __main__)
pipeline.start_polling(interval=30)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
```

### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/ .

EXPOSE 8080

CMD ["gunicorn", "--workers=1", "--threads=2", "--bind=0.0.0.0:8080", "app:app"]
```

### fly.toml (minimal always-on config)

```toml
app = "bne-pcb-api"
primary_region = "syd"  # Sydney — closest to Brisbane

[build]

[[services]]
  internal_port = 8080
  protocol = "tcp"
  auto_stop_machines = "off"
  auto_start_machines = false

  [[services.ports]]
    handlers = ["http"]
    port = 80

  [[services.ports]]
    handlers = ["tls", "http"]
    port = 443

[env]
  PORT = "8080"
```

[CITED: fly.io/docs/launch/autostop-autostart/ for `auto_stop_machines = "off"` semantics]

---

## Data Task: Rebuilding unique_stations.txt

This is the critical non-code task in Phase 1. The current format is:

```
0,albsta,p 
1,albsta,y 
2,albsta,b 
```

The new format needs:

```
0,albsta,p,0
1,albsta,p,1
2,albsta,y,0
3,albsta,y,1
...
```

**Key facts determined from codebase inspection:**

- Current: 203 entries, each `(index, station, colour)` — no direction column [VERIFIED: inspected unique_stations.txt]
- `train_routes.txt` has 67 unique 4-char route prefixes [VERIFIED: counted via awk]
- Bidirectional route pairs exist for most lines (e.g. BRVL↔VLBR, BRBN↔BNBR) [VERIFIED: listed via awk]
- Total LED indices after rebuild: ~202 (fitting within 208 bits of 26 bytes) [CITED: CONTEXT.md D-03]
- The LED `index` values (physical bit positions in the bitmask) must be chosen before rebuilding — the current indices 0-202 are placeholders without direction assignment

**Rebuild approach options:**

1. **Script-generated from static mapping:** Write a Python script that takes the current 203 entries and assigns direction to each based on physical layout convention. This is the Phase 1 data preparation task.
2. **Manual assignment:** Assign direction 0 or 1 to each existing entry by editing the file. Simpler but error-prone at 203 entries.

The choice of which approach to use is a planning decision. [ASSUMED]

**Important:** The LED index values in the rebuilt file become the bit positions in the 26-byte bitmask. These will need to match the physical PCB layout (Phase 3). For Phase 1, any consistent assignment is valid — document it clearly so Phase 3 can conform to it.

---

## Runtime State Inventory

> Phase 1 is greenfield code (new `api/` directory). No rename/refactor — omitted.

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.11 | Docker base image | ✓ (local, user site-packages) | 3.11.x | — |
| Docker | Fly.io deployment | ✓ | 29.2.1 | — |
| flyctl | `fly deploy` | ✗ | — | Install via `brew install flyctl` |
| gtfs-realtime-bindings | Pipeline | ✓ (Python 3.11 env) | 2.0.0 | — |
| requests | HTTP fetch | ✓ | 2.32.3 | — |
| Flask | API server | ✓ (Python 3.11 env) | 3.1.3 | — |
| gunicorn | Production WSGI | ✗ (not installed locally) | — | Install for local testing; Docker installs from requirements.txt |
| TransLink GTFS-RT API | Data feed | Assumed available | — | Last-good bitmask fallback |

[VERIFIED: all availability checks run locally in this session]

**Missing dependencies with no fallback:**
- `flyctl` — must be installed to run `fly deploy`. Install: `brew install flyctl`. Sign-in: `fly auth login`.

**Missing dependencies with fallback:**
- `gunicorn` — not installed locally, but only needed for production. Local dev can use `flask run`. Docker installs via `requirements.txt`.

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| MQTT push to ESP32 | HTTP GET /leds from ESP32 | Phase 1 context session (2026-04-25) | Simpler architecture: no broker, no cloud MQTT, ESP32 polls directly |
| Raspberry Pi always-on | Fly.io cloud API | Phase 1 context session | 24/7 availability without local hardware |
| 2-char route prefix → colour only | 4-char prefix → (colour, direction) | This phase | Enables direction-aware LED mapping |
| unique_stations.txt without direction | unique_stations.txt with direction column | This phase (DATA task) | Lookup key gains direction discriminator |

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Direction convention: dir 0 = heading toward Brisbane (origin != BR), dir 1 = heading away | Architecture Patterns (Pattern 2), Pitfall 4 | LEDs fire on wrong row; requires rebuild of unique_stations.txt + LINES4 |
| A2 | Flask + daemon thread + Lock is the right pattern for this use case | Architecture Patterns (Pattern 1) | Alternative: APScheduler or external cron — but threading is simpler and sufficient |
| A3 | unique_stations.txt rebuild produces ~202 entries with direction assigned per-row | Data Task section | If entry count changes significantly, bitmask size may need adjustment |
| A4 | `entity.vehicle.timestamp == 0` means "not set, treat as fresh" | Code Examples, Pitfall 5 | If 0 is a valid old timestamp, some LEDs would be incorrectly included |
| A5 | Cross-city routes (IPNA, CARW, etc.) can be assigned direction 0 or 1 arbitrarily as long as consistent | Architecture Patterns (Pattern 2) | If user has a specific inbound/outbound meaning for these, direction column values in unique_stations.txt must match |

---

## Open Questions

1. **Direction convention for cross-city routes**
   - What we know: 67 route prefixes, ~30 bidirectional pairs identified. For routes like IPNA (Ipswich→Nambour) and NAIP (Nambour→Ipswich), there is no clear "toward Brisbane" direction.
   - What's unclear: Does the user have a preferred convention (e.g. "northbound = direction 0")?
   - Recommendation: Use alphabetical order of the 4-char prefix as a tiebreaker — the lexicographically lower prefix gets direction 0. This is arbitrary but consistent and automated.

2. **LED index assignment in rebuilt unique_stations.txt**
   - What we know: Current 203 indices are arbitrary. After adding direction, we need to assign physical bit positions.
   - What's unclear: Should inbound and outbound LEDs for the same station/line be adjacent (e.g. index 10 and 11) or grouped by direction (all dir=0 first, then all dir=1)?
   - Recommendation: Keep current station/colour grouping, add adjacent direction indices. This makes the rebuild script simpler and the physical PCB layout more logical.

3. **flyctl account setup**
   - What we know: flyctl is not installed. Fly.io requires account creation and credit card for full features.
   - What's unclear: Does the user already have a Fly.io account?
   - Recommendation: Plan should include a task for `brew install flyctl && fly auth login` before deployment tasks.

---

## Validation Architecture

> `nyquist_validation` is `false` in `.planning/config.json` — this section is omitted per config.

---

## Security Domain

> This is a read-only public API serving non-sensitive LED state data. No authentication, user input, or secrets are involved. The only external call is an outbound GET to the TransLink GTFS-RT API.

**Applicable controls:**
- `requests.get(url, timeout=10)` — prevents hung connections (already in existing code)
- TransLink API URL should be stored as an environment variable, not hardcoded, for future flexibility [ASSUMED best practice]
- No user input to the `/leds` endpoint — no input validation needed
- No secrets to manage beyond a Fly.io account token (handled by `flyctl`, not in code)

---

## Sources

### Primary (HIGH confidence)

- Local codebase — `processoptions.py`, `get_led.py`, `unique_stations.txt`, `train_routes.txt`, `station_ids.txt` inspected directly
- `pip3 index versions <package>` — version verification for Flask 3.1.3, gunicorn 25.3.0, requests 2.33.1, gtfs-realtime-bindings 2.0.0, protobuf 6.33.4
- Python runtime test — gtfs-realtime-bindings confirmed working on Python 3.11, failing on Python 3.14
- `VehiclePosition.DESCRIPTOR.fields` — confirmed `timestamp` field exists in gtfs-realtime-bindings 2.0.0
- Bit-packing Python test — LSB-first byte packing verified with assertions
- [fly.io/docs/launch/autostop-autostart/](https://fly.io/docs/launch/autostop-autostart/) — `auto_stop_machines = "off"` configuration

### Secondary (MEDIUM confidence)

- [fly.io/docs/python/frameworks/flask/](https://fly.io/docs/python/frameworks/flask/) — Flask deployment steps on Fly.io
- [formulae.brew.sh/formula/flyctl](https://formulae.brew.sh/formula/flyctl) — `brew install flyctl` confirmed
- `.planning/research/ARCHITECTURE.md` — prior bit-packing payload design (LSB-first, 26 bytes)

### Tertiary (LOW confidence)

- WebSearch results on Flask background threading thread safety — consistent with common knowledge; not verified against a live Fly.io instance

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all versions verified via pip registry and local import tests
- Architecture: HIGH — patterns derived from existing working code + verified protobuf schema
- Direction encoding: HIGH — verified from `train_routes.txt` structure analysis
- Python 3.11 requirement: HIGH — confirmed by local runtime failure on 3.14, success on 3.11
- Fly.io config: MEDIUM — configuration verified from official docs; actual deployment not tested
- Direction convention (cross-city routes): LOW — requires user decision or empirical validation

**Research date:** 2026-04-25
**Valid until:** 2026-07-25 (stable stack — Flask, gunicorn, Fly.io free tier terms may change)
