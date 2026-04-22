# Testing Patterns

**Analysis Date:** 2026-04-22

## Test Framework

**Runner:**
- Not detected
- No pytest, unittest, or test framework currently configured
- Single test file exists: `testgetgtfs.py` is an ad-hoc test/example script, not part of a framework

**Assertion Library:**
- Not in use; test file relies on manual inspection

**Run Commands:**
```bash
# Manual test execution
python testgetgtfs.py              # Run ad-hoc test script

# Current ad-hoc test output verification
# Expected: prints train count and first 10 trains
```

## Test File Organization

**Location:**
- Ad-hoc test file: `testgetgtfs.py` in project root
- No tests/ or test/ directory structure
- No conftest.py or test configuration files
- Tests are not integrated with project code

**Naming:**
- Test file prefix: `test` (e.g., `testgetgtfs.py`)
- Functions not using test framework: `get_train_positions()` is a data retrieval function, not a test

**Structure:**
```
project-root/
├── testgetgtfs.py          # Ad-hoc verification script (not a real test)
├── process.py              # Main module (no tests)
├── processoptions.py       # Module variant (no tests)
├── get_led.py              # Module (no tests)
└── filtering/
    ├── stops/filter.py     # No tests
    └── routes/routefilter.py  # No tests
```

## Test Structure

**Current Pattern (ad-hoc):**
```python
def get_train_positions():
    url = "https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail"
    response = requests.get(url)
    
    if response.status_code != 200:
        print(f"Error fetching data: {response.status_code}")
        return []
    
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)
    
    trains = []
    for entity in feed.entity:
        if entity.HasField('vehicle'):
            v = entity.vehicle
            trains.append({
                'route_id': v.trip.route_id,
                'stop_id': v.stop_id if v.stop_id else None,
            })
    return trains

if __name__ == "__main__":
    trains = get_train_positions()
    print(f"Found {len(trains)} active trains\n")
    for train in trains[:10]:
        print(train)
```

**Issue:** This is not a test suite; it's an example/verification script that:
1. Calls live API
2. Prints results manually
3. Has no assertions
4. Cannot detect regressions

## Mocking

**Framework:** None in use
- No mock library imported in any files
- No unittest.mock usage detected
- Live API calls in test-like scripts

**Patterns:**
- Current approach: direct HTTP calls to external API
- No fixtures for offline testing
- No dependency injection for testability

**What Should Be Mocked:**
- External API calls: `requests.get()` to Translink GTFS-RT API
- File I/O operations in data loaders
- CSV parsing when testing filtering logic
- Protobuf parsing when testing feed processing

## Fixtures and Factories

**Test Data:**
- None detected; no test data factories or fixtures
- Example data hardcoded in `testgetgtfs.py`: `stop_id = '600016'`, `route_id = 'BRVL-4483'`
- CSV test files would be needed but not found

**Location:**
- No fixtures directory
- No conftest.py
- Data loading functions `load_station_ids()`, `load_unique_stations()` operate on files only

## Coverage

**Requirements:** None enforced

**View Coverage:**
```bash
# No coverage tools configured
# Would need to install pytest-cov
pytest --cov=. --cov-report=term-missing
```

## Test Types

**Unit Tests:**
- Not implemented
- Should test: lookup functions (`get_line()`, `get_station_number()`, `get_colour()`), data loading functions
- Should be isolated from network calls
- Currently missing

**Integration Tests:**
- Not implemented
- Should test: end-to-end data pipeline (fetch → parse → lookup → update state)
- Should mock external API
- Currently only `testgetgtfs.py` approximates this (but with live API)

**E2E Tests:**
- Not implemented
- Not applicable for backend data processing (no user flows)
- Could verify: LED output generation from live train data

## Common Patterns

**Async Testing:**
- Not applicable; no async/await in codebase
- Network calls use synchronous `requests.get()`

**Error Testing:**
- HTTP errors checked with status code: `if response.status_code != 200`
- But no test coverage for error paths
- No tests for missing keys in lookups (`.get()` returns None, not tested)

## Testing Gaps

**Critical Missing Tests:**
1. `process.py` - No tests for `update()`, `get_line()`, `get_station_number()`
2. `processoptions.py` - No tests for LED state management, file loading, CLI argument parsing
3. `get_led.py` - No tests for lookup chain or error messages
4. Filtering modules - No tests for CSV filtering logic or edge cases
5. Error handling - HTTP failures, missing files, malformed data not tested
6. Data loading - File not found, format errors not tested

**Data Validation Not Tested:**
- Station ID existence checks
- Route ID format validation
- Colour mapping completeness
- Duplicate stop IDs
- Stop/route pairs that don't have LED definitions

**Network Resilience Not Tested:**
- Timeout behavior
- Partial response handling
- Connection failures
- Retries and backoff

## Recommended Testing Strategy

**Phase 1: Unit Tests (Priority High)**
```
Tests for lookup/mapping functions:
- test_get_line() with various route_id formats
- test_get_station_number() with valid/invalid stop IDs
- test_get_colour() with hex codes
- test_load_station_ids() with fixture files
- test_load_unique_stations() with fixture files
```

**Phase 2: Integration Tests (Priority High)**
```
Tests for full pipelines:
- test_update_with_mock_api() - mock API response
- test_csv_filtering() with test data files
- test_state_transitions() with sequence of updates
```

**Phase 3: Error Handling (Priority Medium)**
```
Tests for edge cases:
- Missing file handling
- Invalid CSV format
- Malformed protobuf
- Unknown route/stop IDs
- Network timeouts
```

**Phase 4: Coverage (Priority Medium)**
- Target: 80%+ coverage
- Focus on business logic first (lookups, transforms)
- Then IO and error paths

---

*Testing analysis: 2026-04-22*
