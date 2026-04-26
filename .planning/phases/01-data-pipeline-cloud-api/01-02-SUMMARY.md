---
phase: 01-data-pipeline-cloud-api
plan: 02
subsystem: pipeline
tags: [python, gtfs, led-pipeline, threading, bitmask, tdd]

requires:
  - "api/data/unique_stations.txt (408 rows, from Plan 01)"
  - "api/data/lines4.txt (67 rows, from Plan 01)"
  - "api/data/station_ids.txt (from Plan 01)"

provides:
  - "api/pipeline.py — GTFS-RT fetch, LED state computation, bit packing, last-good-state, background polling"
  - "api/test_pipeline.py — 23 unit tests covering all pure functions and update() behaviour"
  - "api/__init__.py — marks api/ as Python package"

affects:
  - 01-03-deploy

tech-stack:
  added: []
  patterns:
    - "Separated pure compute_bitmask_from_feed from network-bound update() for testability"
    - "LSB-first bit packing of LED state into 26-byte bitmask"
    - "Last-good-state preservation: bitmask unchanged on any fetch/parse failure"
    - "Threading lock protects all reads and writes to global _bitmask"
    - "Daemon thread polling every 30s; thread dies automatically when process exits"

key-files:
  created:
    - api/__init__.py
    - api/pipeline.py
    - api/test_pipeline.py
  modified: []

key-decisions:
  - "load_station_ids strips 'place_' prefix so station IDs match unique_stations.txt (e.g. place_censta → censta)"
  - "408 LED indices used as LED_COUNT (actual generated count from Plan 01, not 406 as plan stated)"
  - "compute_bitmask_from_feed is pure (no side effects) so it can be tested without HTTP mocking"
  - "update() wraps protobuf parse in try/except to handle malformed feed without corrupting state"

patterns-established:
  - "Pure helper + stateful wrapper pattern: compute_bitmask_from_feed is testable in isolation"
  - "place_ prefix stripping at load time rather than at lookup time (consistent with processoptions.py)"
  - "timestamp=0 treated as fresh (not stale) per Pitfall 5 in RESEARCH.md"

requirements-completed: [DATA-01, DATA-02, DATA-03, DATA-04, DATA-05, DATA-06, DATA-07]

duration: 3min
completed: 2026-04-26
---

# Phase 01 Plan 02: LED Pipeline Summary

**Direction-aware GTFS-RT pipeline built — 26-byte bitmask from 4-char prefix lookups, per-entity staleness filtering, last-good-state preservation on failure, and background daemon polling every 30s. 23/23 unit tests pass.**

## Performance

- **Duration:** ~3 minutes
- **Started:** 2026-04-26T03:18:29Z
- **Completed:** 2026-04-26T03:21:30Z
- **Tasks:** 2 (each TDD: RED + GREEN)
- **Files modified:** 3 created, 0 modified

## Accomplishments

- Built `api/pipeline.py` implementing all DATA-01 through DATA-07 requirements
- Implemented `pack_led_state` with LSB-first bit packing into 26 bytes
- Implemented `is_stale` correctly handling timestamp=0 as fresh (Pitfall 5)
- Implemented `get_led_index` using 4-char route prefix → LINES4 → (colour, direction) → STATION_TO_LED
- Implemented `compute_bitmask_from_feed` as a pure, testable function
- Implemented `update()` with last-good-state preservation on non-200 / RequestException / parse failure
- Implemented `start_polling()` launching a named daemon thread every 30s
- Protected all `_bitmask` access behind `threading.Lock`
- Verified against live TransLink feed: `update()` returns True, 26-byte bitmask with 15 non-zero bytes

## Task Commits

Each task was committed atomically via TDD:

1. **Task 1: TDD RED — pure-function tests** - `30683af` (test)
2. **Task 1: TDD GREEN — loaders, pack_led_state, is_stale, get_led_index** - `cf5c722` (feat)
3. **Task 2: TDD RED — update/compute/last-good-state tests** - `488ce5e` (test)
4. **Task 2: TDD GREEN — compute_bitmask_from_feed, update, start_polling** - `3092d45` (feat)

## Files Created/Modified

- `api/__init__.py` - Empty file marking api/ as a Python package
- `api/pipeline.py` - Pipeline module: loaders, pure helpers, state management, update, polling (113 lines)
- `api/test_pipeline.py` - 23 unit tests across 4 test classes (250 lines)

## Decisions Made

- **place_ prefix stripping:** `load_station_ids()` strips `place_` from parent_station values at load time. This is consistent with the existing `processoptions.py` pattern and is required because `unique_stations.txt` uses short IDs (censta) while `station_ids.txt` uses `place_censta`. Without this, all `get_led_index` calls return None.
- **408 vs 406 LED count:** Plan stated 406 entries in `unique_stations.txt` but Plan 01 generated 408 rows (documented in 01-01-SUMMARY). Tests use 408 (actual), not 406.
- **Pure function separation:** `compute_bitmask_from_feed(feed_bytes, now)` is extracted as a pure function so it can be tested by constructing fake protobuf messages without mocking HTTP. `update()` is the thin stateful wrapper around it.
- **Exception wrapper in update():** `compute_bitmask_from_feed` call is wrapped in `try/except Exception` to guard against malformed protobuf bytes from upstream. On any parse failure, last-good state is preserved.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Added place_ prefix stripping to load_station_ids**
- **Found during:** Task 1 (Test 9 failing: get_led_index returning None for 600016/BRVL-4483)
- **Issue:** `station_ids.txt` stores parent_station as `place_censta` but `unique_stations.txt` uses `censta`. Without stripping, STATION_TO_LED lookup always fails.
- **Fix:** Added `parent.replace('place_', '')` in `load_station_ids()`, matching the existing pattern in `processoptions.py`.
- **Files modified:** `api/pipeline.py`, `api/test_pipeline.py` (Test 15 assertion updated to expect `censta`)
- **Verification:** Test 9 passed immediately after fix; all 15 tests pass.
- **Committed in:** `cf5c722` (Task 1 feat commit)

**2. [Rule 1 - Bug] Adjusted test_13 expected count from 406 to 408**
- **Found during:** Task 1 (prior context from 01-01-SUMMARY noted actual count is 408)
- **Issue:** Plan stated 406 entries but Plan 01 generated 408 rows (documented deviation in 01-01-SUMMARY).
- **Fix:** Test 13 asserts `len(result) == 408` reflecting actual file content.
- **Files modified:** `api/test_pipeline.py`
- **Committed in:** `30683af` (Task 1 RED commit)

## Known Stubs

None — all functions are fully implemented with real data. The pipeline correctly queries live TransLink data.

## Threat Flags

None — no new network endpoints introduced (pipeline consumes existing public TransLink URL). All threat mitigations from the plan's threat register are implemented:
- T-02-01: `timeout=10` on requests.get
- T-02-02: try/except around compute_bitmask_from_feed in update()
- T-02-04: threading.Lock protects all _bitmask access (2 lock sites: get_bitmask + _set_bitmask)
- T-02-05: update() catches all exception paths; while loop continues regardless

## Self-Check: PASSED

- `api/__init__.py` exists: FOUND
- `api/pipeline.py` exists: FOUND
- `api/test_pipeline.py` exists: FOUND
- Commits `30683af`, `cf5c722`, `488ce5e`, `3092d45`: FOUND
- 23/23 tests pass: VERIFIED
- Live feed update returns True with 26-byte bitmask: VERIFIED

---
*Phase: 01-data-pipeline-cloud-api*
*Completed: 2026-04-26*
