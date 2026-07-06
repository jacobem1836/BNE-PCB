# Graph Report - .  (2026-04-29)

## Corpus Check
- 44 files · ~140,873 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 265 nodes · 321 edges · 27 communities detected
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 51 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Community 0|Community 0]]
- [[_COMMUNITY_Community 1|Community 1]]
- [[_COMMUNITY_Community 2|Community 2]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Community 4|Community 4]]
- [[_COMMUNITY_Community 5|Community 5]]
- [[_COMMUNITY_Community 6|Community 6]]
- [[_COMMUNITY_Community 7|Community 7]]
- [[_COMMUNITY_Community 8|Community 8]]
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_Community 10|Community 10]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Community 12|Community 12]]
- [[_COMMUNITY_Community 13|Community 13]]
- [[_COMMUNITY_Community 14|Community 14]]
- [[_COMMUNITY_Community 15|Community 15]]
- [[_COMMUNITY_Community 16|Community 16]]
- [[_COMMUNITY_Community 17|Community 17]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Community 19|Community 19]]
- [[_COMMUNITY_Community 20|Community 20]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 22|Community 22]]
- [[_COMMUNITY_Community 23|Community 23]]
- [[_COMMUNITY_Community 24|Community 24]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 26|Community 26]]

## God Nodes (most connected - your core abstractions)
1. `compute_bitmask_from_feed()` - 10 edges
2. `TestApp` - 9 edges
3. `pack_led_state()` - 8 edges
4. `update()` - 8 edges
5. `_make_feed()` - 8 edges
6. `loop()` - 7 edges
7. `assign_direction()` - 7 edges
8. `TestGeneratedFile` - 7 edges
9. `get_led_index()` - 7 edges
10. `get_bitmask()` - 7 edges

## Surprising Connections (you probably didn't know these)
- `QR SEQ Network Map image` --references--> `South East Queensland Rail Network`  [EXTRACTED]
  QR_SEQ_Network-Map-final.jpg → CLAUDE.md
- `setup()` --calls--> `statusLedSetup()`  [INFERRED]
  firmware/src/main.cpp → firmware/src/status_led.cpp
- `loop()` --calls--> `statusLedTick()`  [INFERRED]
  firmware/src/main.cpp → firmware/src/status_led.cpp
- `setup()` --calls--> `netSetup()`  [INFERRED]
  firmware/src/main.cpp → firmware/src/net.cpp
- `loop()` --calls--> `netIsConnected()`  [INFERRED]
  firmware/src/main.cpp → firmware/src/net.cpp

## Communities

### Community 0 - "Community 0"
Cohesion: 0.07
Nodes (25): assign_direction(), find_pairs(), load_route_short_names(), main(), Generate api/data/lines4.txt — maps every 4-char route prefix to (colour, direct, Return {prefix4: route_color_hex} from train_routes.txt.      Skips the header r, Map a route_color hex string to a single-letter colour code.      Unknown colour, Assign a direction value per DIRECTION_CONVENTION.md.      Returns:         0 — (+17 more)

### Community 1 - "Community 1"
Cohesion: 0.1
Nodes (17): load_lines4(), load_station_ids(), load_unique_stations(), SEQ train tracker data pipeline.  Implements DATA-01 through DATA-07: - GTFS-RT, Replace the global bitmask. Thread-safe., Launch a daemon thread that calls update() forever every `interval` seconds., Return {stop_id: parent_station}. Reads CSV with header.      Strips the 'place_, Return {(station, colour, direction): led_index}. CSV, no header. (+9 more)

### Community 2 - "Community 2"
Cohesion: 0.14
Nodes (12): leds(), Flask app exposing GET /leds (26-byte bitmask) and GET /health., get_bitmask(), Return the current LED bitmask (26 bytes). Thread-safe., Fetch GTFS-RT, compute bitmask, replace global on success.      Returns True on, update(), Tests 20-23: update() last-good-state preservation and success path., Test 20: HTTP 500 → update() returns False, bitmask unchanged. (+4 more)

### Community 3 - "Community 3"
Cohesion: 0.14
Nodes (16): get_colour(), get_led_index(), get_led_state(), get_led_string(), load_station_ids(), load_unique_stations(), print_status(), Return the current LED state as a list of 0s and 1s. (+8 more)

### Community 4 - "Community 4"
Cohesion: 0.18
Nodes (12): ledsSetup(), ledsWrite(), loop(), setup(), wdtSetup(), netFetchLeds(), netIsConnected(), netLoopReconnect() (+4 more)

### Community 5 - "Community 5"
Cohesion: 0.15
Nodes (12): expand_with_direction(), main(), parse_old_entries(), Generate api/data/unique_stations.txt — expands each (station, colour) entry wit, Parse original unique_stations.txt text into (station, colour) pairs.      Strip, Expand each (station, colour) entry into two rows: dir=0 then dir=1.      Preser, Tests for build_unique_stations.py — must fail before implementation (RED)., parse_old_entries strips trailing whitespace from colour column. (+4 more)

### Community 6 - "Community 6"
Cohesion: 0.18
Nodes (11): compute_bitmask_from_feed(), Pure function: parse protobuf, apply staleness, build bitmask.      Separated fr, _make_feed(), Unit tests for api/pipeline.py — Tasks 1 and 2.  Task 1 tests (1-15): pure funct, Build a minimal GTFS-RT FeedMessage with one vehicle entity., Tests 16-19: compute_bitmask_from_feed pure function., Test 16: entity at known stop on known route → corresponding bit set., Test 17: entity with timestamp > 5 min old → bit NOT set. (+3 more)

### Community 7 - "Community 7"
Cohesion: 0.19
Nodes (9): pack_led_state(), Pack into LSB-first bitmask. Bits beyond n_bytes*8 are ignored., Tests 1-5: pack_led_state LSB-first bit packing., Test 1: first LED maps to byte[0] bit 0 (value 0x01)., Test 2: second LED maps to byte[0] bit 1 (value 0x02)., Test 3: ninth LED maps to byte[1] bit 0., Test 4: 208 bits all set → 26 bytes all 0xFF., Test 5: bits beyond 208 are ignored, no exception. (+1 more)

### Community 8 - "Community 8"
Cohesion: 0.15
Nodes (13): All TransLink routes including bus, BNE PCB SEQ Train Tracker, ESP32 microcontroller, Filtered stop platforms data, Flask REST API layer, TransLink GTFS-RT API, Station index LED mapping, LED display array on PCB (+5 more)

### Community 9 - "Community 9"
Cohesion: 0.24
Nodes (6): Every row has exactly 4 columns: index,station,colour,direction., Document the LED count for hardware budget awareness.          The hardware targ, Generated file has exactly 2 * input_row_count data rows., Indices are sequential 0..N-1 with no gaps., unique_stations.txt colour set is a superset of lines4.txt colour set., TestGeneratedFile

### Community 10 - "Community 10"
Cohesion: 0.21
Nodes (8): get_led_index(), Resolve (stop_id, route_id) -> LED index, or None if any lookup fails., Tests 9-12: get_led_index lookups using real data files., Test 9: stop 600016 (Central) + BRVL-4483 → LED index for (censta, y, 1)., Test 10: unknown stop_id → None., Test 11: unknown route prefix → None., Test 12: None stop_id → None., TestGetLedIndex

### Community 11 - "Community 11"
Cohesion: 0.22
Nodes (10): get_colour(), get_led_index(), get_led_state(), get_led_string(), Extract colour letter from route_id., Get LED index from stop_id and route_id., Fetch train positions and update LED state., Return the current LED state as a list of 0s and 1s. (+2 more)

### Community 12 - "Community 12"
Cohesion: 0.18
Nodes (2): PIPELINE_NO_POLL=1 guard must prevent any gtfs-poller thread from starting., TestApp

### Community 13 - "Community 13"
Cohesion: 0.24
Nodes (7): is_stale(), Return True if timestamp > 0 AND timestamp < now - STALE_SECONDS.      timestamp, Tests 6-8: staleness predicate., Test 6: timestamp=0 means 'not populated' → treat as fresh (not stale)., Test 7: timestamp 301 seconds old → stale., Test 8: timestamp 299 seconds old → not stale., TestIsStale

### Community 14 - "Community 14"
Cohesion: 0.28
Nodes (8): get_active_stations(), get_line(), get_station_number(), Extract line from route_id., Get station number from stop_id., Fetch train positions and update station state., Return dict of station_number -> set of lines for stations with trains., update()

### Community 15 - "Community 15"
Cohesion: 0.4
Nodes (2): get_colour_letter(), load_train_routes()

### Community 16 - "Community 16"
Cohesion: 0.47
Nodes (5): filter_stops(), load_station_ids(), main(), Write only stops whose parent_station exists in station_ids, Load station IDs from the first column of stations.txt

### Community 17 - "Community 17"
Cohesion: 0.67
Nodes (2): filter_station_platforms(), Filter stops.txt to only include rows where stop_name contains     both 'station

### Community 18 - "Community 18"
Cohesion: 0.67
Nodes (2): filter_train_routes(), Filter routes.txt to only include train routes

### Community 19 - "Community 19"
Cohesion: 1.0
Nodes (0): 

### Community 20 - "Community 20"
Cohesion: 1.0
Nodes (2): GTFS direction convention doc, Lines direction mapping (lines4.txt)

### Community 21 - "Community 21"
Cohesion: 1.0
Nodes (0): 

### Community 22 - "Community 22"
Cohesion: 1.0
Nodes (0): 

### Community 23 - "Community 23"
Cohesion: 1.0
Nodes (0): 

### Community 24 - "Community 24"
Cohesion: 1.0
Nodes (0): 

### Community 25 - "Community 25"
Cohesion: 1.0
Nodes (0): 

### Community 26 - "Community 26"
Cohesion: 1.0
Nodes (1): Parent station list with coordinates

## Knowledge Gaps
- **105 isolated node(s):** `Extract colour letter from route_id.`, `Get LED index from stop_id and route_id.`, `Fetch train positions and update LED state.`, `Return the current LED state as a list of 0s and 1s.`, `Return the current LED state as a string of 0s and 1s.` (+100 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Community 19`** (2 nodes): `get_train_positions()`, `testgetgtfs.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 20`** (2 nodes): `GTFS direction convention doc`, `Lines direction mapping (lines4.txt)`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 21`** (1 nodes): `net.h`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 22`** (1 nodes): `config.h`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 23`** (1 nodes): `leds.h`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 24`** (1 nodes): `status_led.h`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 25`** (1 nodes): `routetoline.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 26`** (1 nodes): `Parent station list with coordinates`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `compute_bitmask_from_feed()` connect `Community 6` to `Community 1`, `Community 2`, `Community 7`, `Community 10`, `Community 13`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Why does `pack_led_state()` connect `Community 7` to `Community 1`, `Community 6`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Why does `get_bitmask()` connect `Community 2` to `Community 1`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `compute_bitmask_from_feed()` (e.g. with `.test_16_known_entity_sets_bit()` and `.test_17_stale_entity_excluded()`) actually correct?**
  _`compute_bitmask_from_feed()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `pack_led_state()` (e.g. with `.test_01_byte0_bit0()` and `.test_02_byte0_bit1()`) actually correct?**
  _`pack_led_state()` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Are the 4 inferred relationships involving `update()` (e.g. with `.test_20_status_500_returns_false_preserves_bitmask()` and `.test_21_request_exception_returns_false_preserves_bitmask()`) actually correct?**
  _`update()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Extract colour letter from route_id.`, `Get LED index from stop_id and route_id.`, `Fetch train positions and update LED state.` to the rest of the system?**
  _105 weakly-connected nodes found - possible documentation gaps or missing edges._