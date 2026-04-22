# Architecture

**Analysis Date:** 2026-04-22

## Pattern Overview

**Overall:** Multi-stage data pipeline with lookup-based LED control

**Key Characteristics:**
- Three-layer transformation: raw GTFS data → station/route filtering → real-time train tracking
- Immutable mapping tables for fast lookups
- Real-time polling of Translink GTFS-RT API
- State tracking at station/LED level

## Layers

**Data Acquisition:**
- Purpose: Fetch real-time train position data from external API
- Location: `process.py`, `process1.py`, `processoptions.py`
- Contains: GTFS-RT protocol buffer parsing, HTTP requests
- Depends on: Translink GTFS-RT API, `google.transit.gtfs_realtime_pb2`
- Used by: Core update loop

**Data Transformation & Mapping:**
- Purpose: Transform stop IDs and route IDs into station numbers and line colors
- Location: `get_led.py`, `processoptions.py` (functions)
- Contains: Lookup functions, color extraction logic
- Depends on: Loaded configuration files (station_ids.txt, train_routes.txt, unique_stations.txt)
- Used by: Update routines to correlate train data with physical LED outputs

**Data Filtering & Preparation:**
- Purpose: Pre-process raw GTFS data files into usable lookup tables
- Location: `filtering/stops/filter.py`, `filtering/routes/routefilter.py`
- Contains: CSV parsing, filtering by criteria (station + platform, route_type == 2)
- Depends on: Raw GTFS data files (stops.txt, routes.txt)
- Used by: One-time data preparation before deployment

**State Management:**
- Purpose: Track which stations/LEDs are currently active
- Location: In-memory dictionaries in `process.py` and `process1.py`
- Contains: `station_state` (dict of station_number → set of lines) or `led_state` (list of 0/1)
- Depends on: Update loop results
- Used by: Status printing and LED control output

## Data Flow

**Real-Time Train Tracking:**

1. Poll Translink GTFS-RT API (`update()` function)
2. Parse protobuf FeedMessage to extract vehicle entities
3. For each vehicle entity:
   - Extract `route_id` (e.g., "BRVL-4483")
   - Extract `stop_id` (e.g., "600016")
4. Look up route_id → line color via `get_colour()` / `get_line()` 
5. Look up stop_id → station ID via `STOP_TO_STATION` mapping
6. Update state: station_state[station_number].add(line_color)
7. Print or output active stations/LEDs
8. Sleep 30 seconds and repeat

**State Management:**

- **In process.py:** `station_state` is a dict: `{station_number: {set of line colors}}`
- **In process1.py:** `led_state` is a list: `[0/1 per LED index]`
- State is cleared on each update cycle (not cumulative)
- Only active (non-empty) stations/LEDs are reported

## Key Abstractions

**Lookup Mapping:**
- Purpose: Transform IDs to human-readable/physical representations
- Examples: `STOP_TO_STATION`, `STATIONS`, `LEDS`, `COMBO_TO_LED`
- Pattern: Dictionary with hardcoded or file-loaded key-value pairs

**Route Color Extraction:**
- Purpose: Standardize route identification across different prefix formats
- Examples: Route "BRVL-4483" → prefix "VL" → color "y" (yellow)
- Pattern: String manipulation + dictionary lookup with special case for "BR" prefix

**Stop-to-Station Resolution:**
- Purpose: Map individual stop platforms to parent stations
- Examples: Stop "600016" → "censta" (Central station)
- Pattern: Direct dictionary lookup with fallback to None

**LED Index Resolution:**
- Purpose: Map (station, color) tuples to physical LED array indices
- Examples: ("censta", "r") → index 37
- Pattern: Composite key lookup from `COMBO_TO_LED`

## Entry Points

**process.py (full station tracking):**
- Location: `process.py:__main__`
- Triggers: `python process.py`
- Responsibilities: Continuously fetch train data, display active stations by number and lines

**process1.py (alternate implementation):**
- Location: `process1.py:__main__`
- Triggers: `python process1.py`
- Responsibilities: Same as process.py but using single-letter color codes instead of full color names

**processoptions.py (configurable variant):**
- Location: `processoptions.py:__main__`
- Triggers: `python processoptions.py [-v] [-i SECONDS] [-o]`
- Responsibilities: Fetch train data with CLI options (verbose output, interval control, run-once mode)

**get_led.py (LED index lookup utility):**
- Location: `get_led.py:__main__`
- Triggers: `python get_led.py`
- Responsibilities: Example lookup demonstrating stop_id + route_id → LED index resolution

**Filtering scripts (one-time data prep):**
- Location: `filtering/stops/filter.py`, `filtering/routes/routefilter.py`
- Triggers: Run once to preprocess raw GTFS data
- Responsibilities: Filter stops.txt to platforms, filter routes.txt to train routes (type=2)

## Error Handling

**Strategy:** Graceful degradation with silent failures for network issues

**Patterns:**
- HTTP requests: Check status code, silently skip on non-200 response
- Missing data: Check for None or KeyError, return None or skip update
- File loading: Assume files exist; no error handling for missing files
- No user feedback: Errors silently fail; loop continues

**Gaps:**
- No logging framework (uses `print()` only)
- No validation of loaded data
- No timeout handling for hung API calls

## Cross-Cutting Concerns

**Logging:** Print statements only. No structured logging or error context.

**Validation:** Minimal. Assumes:
- API responses are valid protobuf
- Loaded CSV files have expected columns
- Stop IDs and route IDs exist in lookup tables

**External Integration:** Single API endpoint only (`https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail`)

**Concurrency:** None. Single-threaded polling loop.

---

*Architecture analysis: 2026-04-22*
