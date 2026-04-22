# Coding Conventions

**Analysis Date:** 2026-04-22

## Naming Patterns

**Files:**
- Lowercase with underscores: `process.py`, `get_led.py`, `filter.py`
- Test files use prefix: `testgetgtfs.py`
- Data mapping files: `process.py`, `process1.py`, `processoptions.py` (variants for different implementations)

**Functions:**
- Lowercase with underscores: `get_line()`, `get_station_number()`, `update()`, `filter_station_platforms()`
- Descriptive names indicating purpose: `load_station_ids()`, `load_unique_stations()`, `get_led_state()`

**Variables:**
- Global module-level mappings: `LINES`, `STATIONS`, `STOP_TO_STATION`, `LEDS`, `COLOUR_NAMES`
- Lowercase for local variables: `stop_id`, `route_id`, `station_num`, `led_state`, `filtered_rows`
- State containers: `station_state` (dict), `led_state` (list)
- Lookup variables: `NUM_TO_NAME`, `combo_to_led`, `stop_to_station`

**Constants:**
- `UPPER_SNAKE_CASE` for module-level mappings: `LINES`, `STATIONS`, `STOP_TO_STATION`, `LEDS`
- Inline documentation with comments explaining what each constant represents

**Types:**
- Dictionary constants for configuration: `{'prefix': 'line_name', ...}`
- Set operations for active state tracking: `set()` for tracking active lines per station
- Tuple pairs for compound keys: `(station_id, colour)` used as dictionary keys

## Code Style

**Formatting:**
- No formal formatter detected; inconsistent but readable code
- Files follow basic PEP 8 structure with 4-space indentation
- Comment style: single-line `#` comments inline and above code blocks

**Linting:**
- No linting configuration detected (.pylintrc, setup.cfg absent)
- No type checking configuration (no mypy config)
- No formatting tools configured (no black, isort configs)

**Line Length:**
- Generally under 80 characters; some longer inline dictionary definitions (up to ~90 chars)
- Wrapped constants written inline rather than broken across lines

## Import Organization

**Order (observed):**
1. Standard library imports: `import csv`, `import requests`, `import argparse`, `import time`
2. Third-party imports: `from google.transit import gtfs_realtime_pb2`
3. Local imports: None (single-file modules or functions defined inline)

**Path Aliases:**
- None detected; all imports use absolute names

**Patterns:**
- Import statements appear at top of files
- Some imports appear in `if __name__ == "__main__":` blocks: `import time`
- Conditional imports within main blocks for optional features

## Error Handling

**Patterns:**
- Exception handling in network operations: `response.status_code` checks in `update()` function
- Try-except block in `processoptions.py`: catches `requests.RequestException` and returns `False`
- Early returns on validation failure: `if not route_id or len(route_id) < 4: return None`
- Graceful degradation: returns `None` instead of raising errors for missing lookups

**Example from `processoptions.py`:**
```python
try:
    response = requests.get(url, timeout=10)
    if response.status_code != 200:
        return False
except requests.RequestException:
    return False
```

**Example from `process.py`:**
```python
def get_line(route_id):
    """Extract line from route_id."""
    if not route_id or len(route_id) < 4:
        return None
```

## Logging

**Framework:** `print()` statements only; no logging module
- Status output: `print(f"...")`  for displaying results
- Debug output: `print(f"Filtered {len(filtered_rows)} rows...")` in filtering functions
- Test output: `print(f"Found {len(trains)} active trains\n")`

**Patterns:**
- Information displayed with `print()` in main execution blocks
- Formatted strings with f-strings for dynamic values
- Status printed to stdout in polling loops with timestamps via `time.sleep()`

## Comments

**When to Comment:**
- Above data structure definitions: `# Line prefix to line name mapping`
- Explaining non-obvious transformations: `# Remove 'place_' prefix`
- Clarifying business logic: `# Filter rows where route_type is 2 (train line)`
- Commented-out code for exploration: `# if 'bus' not in stop_name...` in `filter.py`

**JSDoc/TSDoc:**
- Minimal docstrings present
- Function docstrings found in some files: `get_line()`, `get_station_number()`, `filter_station_platforms()`
- Format: One-line docstring describing behavior
- Example from `process.py`:
  ```python
  def get_line(route_id):
      """Extract line from route_id."""
  ```

## Function Design

**Size:**
- Functions are small and focused: 5-30 lines typically
- Data loading functions: 8-15 lines
- Data transformation functions: 5-10 lines
- Main loop/orchestration: up to 30 lines

**Parameters:**
- Most functions take 1-3 parameters
- File I/O functions take filename: `load_station_ids(filename='station_ids.txt')`
- Lookup functions take one key: `get_line(route_id)`, `get_station_number(stop_id)`
- Utilities take optional defaults: `timeout=10` in network calls

**Return Values:**
- Functions return relevant types: `dict`, `list`, `set`, `int`, `str`, `bool`, `None`
- Lookup functions return `None` on miss: `return LINES.get(prefix)`
- State functions return internal state: `return led_state`
- Validation returns early with falsy value: `return False` on error

## Module Design

**Exports:**
- Single-file modules (no `__init__.py` files detected)
- Script files include `if __name__ == "__main__":` blocks for direct execution
- Data structures and functions intended as public (no underscore prefix)

**Barrel Files:**
- None present; filtering module has separate files per task: `filter.py`, `routefilter.py`, `routetoline.py`

**Global State:**
- Module-level configuration constants: `LINES`, `STATIONS`, `LEDS`
- Loaded runtime state: `station_state`, `led_state`, `STOP_TO_STATION` (loaded at module init)
- State modified by `update()` function: `global station_state` or `global led_state`

## Data Structures

**Configuration Constants (observed):**
- Dictionary mappings for static lookups: `LINES = {'prefix': 'line_color', ...}`
- Nested dictionaries for complex relationships: `LEDS = {0: ('station_id', 'colour'), ...}`
- Dictionaries for reverse lookups: `NUM_TO_NAME`, `combo_to_led`, `stop_to_station`

**State Containers:**
- Dict for per-station state: `station_state = {num: set() for num in STATIONS.values()}`
- List for per-LED state: `led_state = [0] * len(LEDS)` (boolean array)
- Sets for membership tracking: `station_state[num] = set()` for active line tracking

**File I/O:**
- CSV reader/writer with headers: `csv.reader()` with `header = next(reader)` pattern
- String parsing with `split(',')` for custom delimiters
- File operations with context managers: `with open(...) as f:`

---

*Convention analysis: 2026-04-22*
