<!-- GSD:project-start source:PROJECT.md -->
## Project

**BNE PCB — SEQ Train Tracker**

A custom PCB display device that shows real-time train positions across the entire SEQ (South East Queensland) rail network. Each train line is represented by two rows of LEDs (inbound and outbound), with one LED per station per direction — lighting up when a train is at that station. Driven by an ESP32 with live data from the TransLink GTFS-RT API.

**Core Value:** A glanceable physical display showing where every SEQ train is right now — purely through LEDs on a bare PCB.

### Constraints

- **Hardware**: ESP32 — GPIO count limits how many LEDs can be driven directly; likely needs shift registers or addressable LEDs
- **Data**: TransLink GTFS-RT API — rate limits unknown, current polling interval 30s
- **Form factor**: Bare PCB — no enclosure, purely functional display object
- **Power**: USB-powered (assumed), no battery requirement
<!-- GSD:project-end -->

<!-- GSD:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- Python 3.14.3 - Core application logic for GTFS data processing and LED mapping
## Runtime
- Python 3.14.3
- System Python (no virtual environment detected in repo)
- pip (Python package manager)
- Lockfile: Not detected
## Frameworks
- None explicitly used (uses standard library modules)
- Not detected
- argparse - Command-line argument parsing (built-in)
## Key Dependencies
- `requests` [version not pinned] - HTTP library for fetching GTFS realtime data from Brisbane transport API
- `protobuf` (google.transit.gtfs_realtime_pb2) [version not pinned] - Protocol Buffers for parsing GTFS realtime message format
- `csv` - CSV file reading/writing (built-in)
- `argparse` - CLI argument parsing (built-in)
## Configuration
- No environment configuration detected
- No `.env` file present
- All configuration hardcoded in scripts or read from local files
- No build configuration files detected
- No setup.py, pyproject.toml, or requirements.txt present
## Platform Requirements
- Python 3.14.3
- read/write access to local CSV files (station_ids.txt, train_routes.txt, unique_stations.txt)
- Python 3.14.3
- Network access to https://gtfsrt.api.translink.com.au (GTFS Realtime API endpoint)
- read/write access to local CSV files for mapping data
## Data Files
- `station_ids.txt` - Stop ID to parent station mappings (CSV format)
- `train_routes.txt` - Train route definitions with color codes (CSV format)
- `unique_stations.txt` - LED index mappings for station/color combinations (CSV format)
- Output varies by script but includes:
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

## Naming Patterns
- Lowercase with underscores: `process.py`, `get_led.py`, `filter.py`
- Test files use prefix: `testgetgtfs.py`
- Data mapping files: `process.py`, `process1.py`, `processoptions.py` (variants for different implementations)
- Lowercase with underscores: `get_line()`, `get_station_number()`, `update()`, `filter_station_platforms()`
- Descriptive names indicating purpose: `load_station_ids()`, `load_unique_stations()`, `get_led_state()`
- Global module-level mappings: `LINES`, `STATIONS`, `STOP_TO_STATION`, `LEDS`, `COLOUR_NAMES`
- Lowercase for local variables: `stop_id`, `route_id`, `station_num`, `led_state`, `filtered_rows`
- State containers: `station_state` (dict), `led_state` (list)
- Lookup variables: `NUM_TO_NAME`, `combo_to_led`, `stop_to_station`
- `UPPER_SNAKE_CASE` for module-level mappings: `LINES`, `STATIONS`, `STOP_TO_STATION`, `LEDS`
- Inline documentation with comments explaining what each constant represents
- Dictionary constants for configuration: `{'prefix': 'line_name', ...}`
- Set operations for active state tracking: `set()` for tracking active lines per station
- Tuple pairs for compound keys: `(station_id, colour)` used as dictionary keys
## Code Style
- No formal formatter detected; inconsistent but readable code
- Files follow basic PEP 8 structure with 4-space indentation
- Comment style: single-line `#` comments inline and above code blocks
- No linting configuration detected (.pylintrc, setup.cfg absent)
- No type checking configuration (no mypy config)
- No formatting tools configured (no black, isort configs)
- Generally under 80 characters; some longer inline dictionary definitions (up to ~90 chars)
- Wrapped constants written inline rather than broken across lines
## Import Organization
- None detected; all imports use absolute names
- Import statements appear at top of files
- Some imports appear in `if __name__ == "__main__":` blocks: `import time`
- Conditional imports within main blocks for optional features
## Error Handling
- Exception handling in network operations: `response.status_code` checks in `update()` function
- Try-except block in `processoptions.py`: catches `requests.RequestException` and returns `False`
- Early returns on validation failure: `if not route_id or len(route_id) < 4: return None`
- Graceful degradation: returns `None` instead of raising errors for missing lookups
## Logging
- Status output: `print(f"...")`  for displaying results
- Debug output: `print(f"Filtered {len(filtered_rows)} rows...")` in filtering functions
- Test output: `print(f"Found {len(trains)} active trains\n")`
- Information displayed with `print()` in main execution blocks
- Formatted strings with f-strings for dynamic values
- Status printed to stdout in polling loops with timestamps via `time.sleep()`
## Comments
- Above data structure definitions: `# Line prefix to line name mapping`
- Explaining non-obvious transformations: `# Remove 'place_' prefix`
- Clarifying business logic: `# Filter rows where route_type is 2 (train line)`
- Commented-out code for exploration: `# if 'bus' not in stop_name...` in `filter.py`
- Minimal docstrings present
- Function docstrings found in some files: `get_line()`, `get_station_number()`, `filter_station_platforms()`
- Format: One-line docstring describing behavior
- Example from `process.py`:
## Function Design
- Functions are small and focused: 5-30 lines typically
- Data loading functions: 8-15 lines
- Data transformation functions: 5-10 lines
- Main loop/orchestration: up to 30 lines
- Most functions take 1-3 parameters
- File I/O functions take filename: `load_station_ids(filename='station_ids.txt')`
- Lookup functions take one key: `get_line(route_id)`, `get_station_number(stop_id)`
- Utilities take optional defaults: `timeout=10` in network calls
- Functions return relevant types: `dict`, `list`, `set`, `int`, `str`, `bool`, `None`
- Lookup functions return `None` on miss: `return LINES.get(prefix)`
- State functions return internal state: `return led_state`
- Validation returns early with falsy value: `return False` on error
## Module Design
- Single-file modules (no `__init__.py` files detected)
- Script files include `if __name__ == "__main__":` blocks for direct execution
- Data structures and functions intended as public (no underscore prefix)
- None present; filtering module has separate files per task: `filter.py`, `routefilter.py`, `routetoline.py`
- Module-level configuration constants: `LINES`, `STATIONS`, `LEDS`
- Loaded runtime state: `station_state`, `led_state`, `STOP_TO_STATION` (loaded at module init)
- State modified by `update()` function: `global station_state` or `global led_state`
## Data Structures
- Dictionary mappings for static lookups: `LINES = {'prefix': 'line_color', ...}`
- Nested dictionaries for complex relationships: `LEDS = {0: ('station_id', 'colour'), ...}`
- Dictionaries for reverse lookups: `NUM_TO_NAME`, `combo_to_led`, `stop_to_station`
- Dict for per-station state: `station_state = {num: set() for num in STATIONS.values()}`
- List for per-LED state: `led_state = [0] * len(LEDS)` (boolean array)
- Sets for membership tracking: `station_state[num] = set()` for active line tracking
- CSV reader/writer with headers: `csv.reader()` with `header = next(reader)` pattern
- String parsing with `split(',')` for custom delimiters
- File operations with context managers: `with open(...) as f:`
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

## Pattern Overview
- Three-layer transformation: raw GTFS data → station/route filtering → real-time train tracking
- Immutable mapping tables for fast lookups
- Real-time polling of Translink GTFS-RT API
- State tracking at station/LED level
## Layers
- Purpose: Fetch real-time train position data from external API
- Location: `process.py`, `process1.py`, `processoptions.py`
- Contains: GTFS-RT protocol buffer parsing, HTTP requests
- Depends on: Translink GTFS-RT API, `google.transit.gtfs_realtime_pb2`
- Used by: Core update loop
- Purpose: Transform stop IDs and route IDs into station numbers and line colors
- Location: `get_led.py`, `processoptions.py` (functions)
- Contains: Lookup functions, color extraction logic
- Depends on: Loaded configuration files (station_ids.txt, train_routes.txt, unique_stations.txt)
- Used by: Update routines to correlate train data with physical LED outputs
- Purpose: Pre-process raw GTFS data files into usable lookup tables
- Location: `filtering/stops/filter.py`, `filtering/routes/routefilter.py`
- Contains: CSV parsing, filtering by criteria (station + platform, route_type == 2)
- Depends on: Raw GTFS data files (stops.txt, routes.txt)
- Used by: One-time data preparation before deployment
- Purpose: Track which stations/LEDs are currently active
- Location: In-memory dictionaries in `process.py` and `process1.py`
- Contains: `station_state` (dict of station_number → set of lines) or `led_state` (list of 0/1)
- Depends on: Update loop results
- Used by: Status printing and LED control output
## Data Flow
- **In process.py:** `station_state` is a dict: `{station_number: {set of line colors}}`
- **In process1.py:** `led_state` is a list: `[0/1 per LED index]`
- State is cleared on each update cycle (not cumulative)
- Only active (non-empty) stations/LEDs are reported
## Key Abstractions
- Purpose: Transform IDs to human-readable/physical representations
- Examples: `STOP_TO_STATION`, `STATIONS`, `LEDS`, `COMBO_TO_LED`
- Pattern: Dictionary with hardcoded or file-loaded key-value pairs
- Purpose: Standardize route identification across different prefix formats
- Examples: Route "BRVL-4483" → prefix "VL" → color "y" (yellow)
- Pattern: String manipulation + dictionary lookup with special case for "BR" prefix
- Purpose: Map individual stop platforms to parent stations
- Examples: Stop "600016" → "censta" (Central station)
- Pattern: Direct dictionary lookup with fallback to None
- Purpose: Map (station, color) tuples to physical LED array indices
- Examples: ("censta", "r") → index 37
- Pattern: Composite key lookup from `COMBO_TO_LED`
## Entry Points
- Location: `process.py:__main__`
- Triggers: `python process.py`
- Responsibilities: Continuously fetch train data, display active stations by number and lines
- Location: `process1.py:__main__`
- Triggers: `python process1.py`
- Responsibilities: Same as process.py but using single-letter color codes instead of full color names
- Location: `processoptions.py:__main__`
- Triggers: `python processoptions.py [-v] [-i SECONDS] [-o]`
- Responsibilities: Fetch train data with CLI options (verbose output, interval control, run-once mode)
- Location: `get_led.py:__main__`
- Triggers: `python get_led.py`
- Responsibilities: Example lookup demonstrating stop_id + route_id → LED index resolution
- Location: `filtering/stops/filter.py`, `filtering/routes/routefilter.py`
- Triggers: Run once to preprocess raw GTFS data
- Responsibilities: Filter stops.txt to platforms, filter routes.txt to train routes (type=2)
## Error Handling
- HTTP requests: Check status code, silently skip on non-200 response
- Missing data: Check for None or KeyError, return None or skip update
- File loading: Assume files exist; no error handling for missing files
- No user feedback: Errors silently fail; loop continues
- No logging framework (uses `print()` only)
- No validation of loaded data
- No timeout handling for hung API calls
## Cross-Cutting Concerns
- API responses are valid protobuf
- Loaded CSV files have expected columns
- Stop IDs and route IDs exist in lookup tables
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, or `.github/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
