# Codebase Concerns

**Analysis Date:** 2026-04-22

## Tech Debt

**Global State Mutation in LED and Station Tracking:**
- Issue: All main modules (`process.py`, `process1.py`, `get_led.py`, `processoptions.py`) use mutable global state (`station_state`, `led_state`) that gets reassigned in-place. This violates immutability principles and makes state management fragile.
- Files: `process.py` (lines 286, 323-324), `process1.py` (lines 340, 382), `get_led.py` (lines 340, 382), `processoptions.py` (lines 63, 105)
- Impact: Difficult to reason about state changes; potential race conditions if modules are used concurrently; state mutations in the `update()` function make testing harder; global variable reassignment (e.g., `led_state = [0] * 204` at line 382 in `get_led.py`) creates a new list instead of mutating the global, breaking references held by other code
- Fix approach: Extract state into a class (e.g., `LEDTracker`, `StationTracker`) that manages state internally; return new state objects from update functions instead of mutating globals; use dependency injection to pass state handlers to functions

**Hardcoded Data Structures:**
- Issue: Station IDs, stop-to-station mappings, and LED configurations are hardcoded as dictionary literals (500+ lines in `process.py`, `process1.py`, `get_led.py`). Any updates to Brisbane's transit network require manual code changes.
- Files: `process.py` (lines 5-31, 34-188, 191-283), `process1.py` (lines 4-31, 34-239, 245-337), `get_led.py` (lines 4-31, 34-239, 245-337), `processoptions.py` (entire LEDS dictionary and STOP_TO_STATION)
- Impact: Maintenance burden; no way to handle network changes without redeploying code; data duplication across files (same mappings in 3+ places)
- Fix approach: Load all mappings from external files (GTFS feeds or config CSVs) at startup; implement a configuration loader that validates data integrity; reduce to a single source of truth

**Data Duplication Across Modules:**
- Issue: The same station-to-line mappings and stop-to-station lookups are defined identically in `process.py`, `process1.py`, `get_led.py`, and `processoptions.py`. Maintaining consistency across four copies is error-prone.
- Files: `process.py`, `process1.py`, `get_led.py`, `processoptions.py` (all contain LINES, STATIONS/LEDS, STOP_TO_STATION)
- Impact: Bug fixes or updates must be applied to 4 locations; inconsistencies can cause silent failures
- Fix approach: Create a shared module (`config.py` or `transit_data.py`) that exports all mappings once; import from that module in all consumers

**Missing Timeout and Error Recovery in API Calls:**
- Issue: `testgetgtfs.py` (line 6) makes an unauthenticated request to the transit API with no timeout; `process.py` (line 315) has a timeout but silently returns on failure; no retry logic, no fallback behavior
- Files: `testgetgtfs.py` (lines 4-6), `process.py` (lines 315-317), `process1.py` (lines 371-376), `get_led.py` (lines 369-376), `processoptions.py` (lines 92-99)
- Impact: Infinite hangs if API is slow (testgetgtfs.py); silent failures hide network issues; continuous polling without backoff could hammer the API
- Fix approach: Add exponential backoff for retries; implement circuit breaker pattern; log failures with timestamps; add health check endpoint; consider caching last-known state

## Known Bugs

**Global State Not Updated in API Fetch Failure:**
- Bug: In `process.py` (line 317), if API response status is not 200, the function returns early without logging. The state is never cleared, so stale data from the previous update persists.
- Symptoms: Old train positions continue to appear as active even after trains have moved or the API fails
- Files: `process.py` (lines 316-317)
- Trigger: API returns non-200 status code (network error, temporary outage)
- Workaround: Manual restart of the polling loop; no automatic recovery

**`led_state` Assignment Creates New Object (Line 382 in `get_led.py`):**
- Bug: The global `led_state` is reassigned with `led_state = [0] * 204` instead of clearing in-place. If external code holds a reference to the original list, it won't see updates.
- Symptoms: Get functions return stale state; integration with hardware control systems fails silently
- Files: `get_led.py` (line 382), `process1.py` (line 382), `processoptions.py` (line 105)
- Trigger: Any call to `update()` 
- Workaround: Always call `get_led_state()` after update, never cache the result

**Missing Error Handling in File I/O:**
- Bug: All filter scripts assume files exist and are readable. No validation of file format or existence checks.
- Files: `filtering/stops/filter.py` (line 8), `filtering/stops/filter2.py` (line 11), `filtering/routes/routefilter.py` (line 8), `processoptions.py` (lines 59-60)
- Trigger: Missing or corrupt input files
- Workaround: Manual file verification before running scripts
- Impact: Scripts crash with cryptic errors; no guidance to user on what went wrong

**Commented-Out Logic in filter.py:**
- Bug: Line 22 in `filtering/stops/filter.py` is commented out, suggesting incomplete filtering logic that was disabled. Unclear if this was intentional.
- Files: `filtering/stops/filter.py` (line 22)
- Impact: Bus stations may be included when they shouldn't be; feature was started but abandoned

## Security Considerations

**No Input Validation on Protobuf Feed:**
- Risk: The GTFS-RT feed is parsed directly from the API response without validating structure. Malformed or malicious data could cause crashes.
- Files: `process.py` (lines 319-320), `process1.py` (lines 378-379), `get_led.py` (lines 378-379), `testgetgtfs.py` (lines 12-13)
- Current mitigation: None (relies on API trustworthiness)
- Recommendations: Validate protobuf message before parsing; catch and log parsing exceptions; add schema validation; implement rate limiting on feed polling

**No Authentication on External API:**
- Risk: The Translink API endpoint is publicly accessible. No API key or authentication is used. If the endpoint is changed to require auth, all clients fail silently.
- Files: All files using the URL `https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail`
- Current mitigation: API is currently public (but this could change)
- Recommendations: Parameterize API credentials; support environment variable for API key; document API access requirements

**No HTTPS Certificate Validation:**
- Risk: `requests.get()` uses HTTPS but does not explicitly verify certificates. Vulnerable to MITM if certificate is compromised.
- Files: `process.py` (line 315), `process1.py` (line 95), `get_led.py` (line 92), `testgetgtfs.py` (line 6), `processoptions.py` (line 95)
- Current mitigation: Default SSL verification in `requests` (should be enabled by default in modern versions)
- Recommendations: Explicitly set `verify=True` on all requests; consider certificate pinning for critical API calls

## Performance Bottlenecks

**Synchronous API Polling Blocks Main Loop:**
- Problem: All modules use blocking `requests.get()` with 10-second timeout in a loop with 30-second sleep. Each update blocks for up to 10 seconds.
- Files: `process.py` (lines 354-355, 315), `process1.py` (lines 167-177, 95), `get_led.py` (lines 409-428, 92), `processoptions.py` (lines 155-177, 95)
- Cause: Synchronous network I/O; no async/await or threading
- Improvement path: Use `asyncio` for concurrent polling; implement connection pooling; add separate thread for API updates if integrating with hardware control

**Large Lookup Tables Hardcoded in Memory:**
- Problem: 200+ lines of dictionaries for stop/station/LED mappings are loaded into memory at module import time. This is inefficient if only a subset of mappings is needed.
- Files: All main modules
- Cause: No lazy loading; no indexing optimization
- Improvement path: Load mappings on-demand; implement caching; use a database or external config service if network updates are needed; consider a trie or hash table for faster lookups

**No Caching of API Results:**
- Problem: Fetches the entire vehicle position feed every 30 seconds even if external clients only check occasionally. Each fetch re-parses and re-processes hundreds of vehicles.
- Files: All modules with `update()` functions
- Improvement path: Cache the last feed result with a TTL; only re-fetch if cache expires; implement background async refresh

## Fragile Areas

**Route ID Prefix Extraction Logic:**
- Files: `process.py` (lines 289-298), `process1.py` (lines 66-75), `get_led.py` (lines 343-352), `processoptions.py` (lines 66-75)
- Why fragile: Special case for 'BR' prefix (checks `route_id[2:4]` if starts with 'BR') is undocumented. If route ID format changes or new prefixes are added, this logic breaks silently.
- Safe modification: Add unit tests for all known prefix patterns; document the prefix extraction rules; add logging when a prefix is not recognized
- Test coverage: No tests; logic is only tested manually against live API data
- Impact: Unknown routes map to `None`, leading to LEDs or stations not being updated

**Stop ID Lookup Failures Are Silent:**
- Files: `process.py` (lines 301-306), `process1.py` (lines 78-85), `get_led.py` (lines 355-362), `processoptions.py` (lines 78-85)
- Why fragile: If a stop_id is not in `STOP_TO_STATION`, the function returns `None` and the train position is silently ignored. No way to detect that a stop is missing from the mapping.
- Safe modification: Log a warning when a stop_id is not found; maintain a set of "unknown stops" and report periodically; add a validation script to check that all active stops are mapped
- Test coverage: No coverage of unmapped stops
- Impact: Trains at newly-added or renamed stations won't appear; no visibility into what's being missed

**No Validation of Mapping Completeness:**
- Files: All modules with hardcoded mappings
- Why fragile: The STOP_TO_STATION dictionary may become out-of-sync with the actual Brisbane transit network. No automated check to verify all stops are mapped or that mappings are current.
- Safe modification: Add a validation script that loads the latest GTFS static feed and checks for unmapped stops; run validation at startup or in CI; add unit tests with a known subset of stops
- Test coverage: None
- Impact: Silent failures when the transit network is updated

## Scaling Limits

**Single-Threaded Polling Cannot Serve Multiple Clients:**
- Current capacity: Each module instance services one client (one hardware interface or one API endpoint)
- Limit: If multiple devices need the LED state, each must run its own polling instance and make its own API calls, multiplying load
- Scaling path: Refactor into a server (Flask, FastAPI, or simple socket) that polls once and broadcasts to all connected clients; implement pub/sub pattern

**Hardcoded List Size for LED State:**
- Current capacity: 204 LEDs (fixed in `get_led.py` line 340 and elsewhere)
- Limit: If more LEDs are added to the physical hardware, code must be rewritten
- Scaling path: Load LED count from configuration; make list size dynamic based on LEDS dictionary

**No Horizontal Scaling for API Requests:**
- Current capacity: Single instance polling Translink API every 30 seconds
- Limit: If many displays or systems need the same data, each makes independent API calls (amplifying request volume)
- Scaling path: Centralized polling service with cache/pub-sub; request deduplication

## Dependencies at Risk

**`requests` Library with No Version Lock:**
- Risk: Behavior of SSL verification, timeout handling, or retry logic could change between versions
- Impact: Unpinned dependency could break API communication silently
- Migration plan: Add `requirements.txt` with pinned versions; test all network code against min/max supported versions; consider using `httpx` for async support

**`protobuf` Library (via `google.transit`):**
- Risk: GTFS-RT protobuf schema could change; library API could shift
- Impact: Feed parsing could fail or silently produce wrong data
- Migration plan: Validate protobuf version matches Translink's GTFS-RT specification; add schema version checks; consider vendoring the .proto file

**No Package Management:**
- Risk: Dependencies are never explicitly declared; unclear what versions are required
- Impact: Code may fail on fresh environment; impossible to reproduce bugs across machines
- Migration plan: Create `requirements.txt` with all dependencies; document Python version; add setup.py or pyproject.toml

## Missing Critical Features

**No Persistence or Logging:**
- Problem: Train positions are computed but never logged or stored. History is lost when the process restarts.
- Blocks: Cannot debug why a specific train was or wasn't shown; no audit trail
- Recommendation: Add structured logging with rotation; optional SQLite persistence for analytics

**No Configuration Management:**
- Problem: All configuration (API URL, polling interval, station/LED mappings) is hardcoded or passed as CLI args
- Blocks: Cannot deploy to multiple environments without modifying code
- Recommendation: Use environment variables or config files (YAML/JSON) for all settings

**No Graceful Shutdown:**
- Problem: The infinite loops in `__main__` blocks have no signal handlers. Keyboard interrupt crashes abruptly.
- Blocks: Cannot cleanly shut down hardware or finalize logs
- Recommendation: Add signal handlers (`SIGTERM`, `SIGINT`) to allow cleanup

**No Monitoring or Health Checks:**
- Problem: No way to detect if the polling is stalled, the API is unreachable, or the hardware is unresponsive
- Blocks: Production systems have no visibility into service health
- Recommendation: Export metrics (last update time, API error count, LED update count); expose a `/health` endpoint

## Test Coverage Gaps

**No Unit Tests for Route ID Prefix Extraction:**
- What's not tested: The `get_line()` and `get_colour()` functions that extract line/colour from route_id
- Files: `process.py` (lines 289-298), `process1.py` (lines 66-75), `get_led.py` (lines 343-352), `processoptions.py` (lines 66-75)
- Risk: Changes to prefix logic or new route formats could break silently
- Priority: High (logic is brittle and only tested against live API)

**No Unit Tests for Lookup Functions:**
- What's not tested: `get_station_number()`, `get_led_index()` and their edge cases (None values, missing keys)
- Files: `process.py` (lines 301-306), `process1.py` (lines 78-85), `get_led.py` (lines 355-362), `processoptions.py` (lines 78-85)
- Risk: Silent failures if lookups return None; no coverage of unmapped stops or unknown routes
- Priority: High (edge cases go untested)

**No Integration Tests for API Polling:**
- What's not tested: The full flow from API fetch to state update; handling of malformed responses; error recovery
- Files: `process.py` (lines 309-339), `process1.py` (lines 88-121), `get_led.py` (lines 365-396), `processoptions.py` (lines 88-121)
- Risk: Changes to error handling or state mutations could introduce bugs that only appear in production
- Priority: Medium (requires mocking the Translink API)

**No Tests for Filter Scripts:**
- What's not tested: CSV parsing logic, filtering criteria, output file format
- Files: `filtering/stops/filter.py`, `filtering/stops/filter2.py`, `filtering/routes/routefilter.py`
- Risk: Silent data corruption if filter logic is changed
- Priority: Medium (data pipeline correctness is important)

**No Type Checking:**
- What's not tested: Function signatures and return types
- Issue: Python files have no type annotations; no static analysis
- Recommendation: Add type annotations to all functions; run `mypy` in CI

---

*Concerns audit: 2026-04-22*
