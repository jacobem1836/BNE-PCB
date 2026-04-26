---
phase: 01-data-pipeline-cloud-api
plan: 01
subsystem: data
tags: [python, gtfs, csv, led-mapping, direction-aware]

requires: []

provides:
  - "api/data/unique_stations.txt — 4-column CSV with direction column (408 LED indices)"
  - "api/data/lines4.txt — 67 rows mapping 4-char route prefixes to (colour, direction)"
  - "api/data/station_ids.txt — byte-identical copy of project-root file"
  - "api/data/train_routes.txt — byte-identical copy of project-root file"
  - "api/data/DIRECTION_CONVENTION.md — documented direction assignment rules"
  - "scripts/build_lines4.py — deterministic regeneration script with tests"
  - "scripts/build_unique_stations.py — deterministic regeneration script with tests"

affects:
  - 01-02-pipeline
  - 01-03-deploy

tech-stack:
  added: []
  patterns:
    - "Data file regeneration via committed Python scripts (reproducibility)"
    - "TDD for data transformation logic (unittest stdlib)"
    - "Direction encoded as 0=toward CBD / 1=away from CBD in all data files"

key-files:
  created:
    - api/data/unique_stations.txt
    - api/data/lines4.txt
    - api/data/station_ids.txt
    - api/data/train_routes.txt
    - api/data/DIRECTION_CONVENTION.md
    - scripts/build_lines4.py
    - scripts/test_build_lines4.py
    - scripts/build_unique_stations.py
    - scripts/test_build_unique_stations.py
    - unique_stations.txt (copied to worktree — was untracked in main repo)
  modified: []

key-decisions:
  - "Direction convention: BR-prefix routes = away from CBD (direction=1), all others = toward CBD (direction=0)"
  - "Cross-network / loop routes use lexicographic tiebreaker with direction=0 for lex-smaller prefix"
  - "Hex colour mapping updated from plan's legacy codes to actual TransLink data codes (E31837=r, 00467F=b, 1578BE=t, A54399=p)"
  - "408 LED indices (204 source entries x 2 directions) documented as exceeding 208-bit hardware budget; to be resolved in Phase 3 PCB layout"

patterns-established:
  - "All data files live under api/data/ for Docker packaging"
  - "Generator scripts in scripts/ are deterministic and committed; regeneration produces identical output"
  - "direction=0 is inbound (toward CBD), direction=1 is outbound (away from CBD) — consistent across both data files"

requirements-completed: [DATA-03, DATA-04, DATA-05]

duration: 4min
completed: 2026-04-26
---

# Phase 01 Plan 01: Data Foundation Summary

**Direction-aware LED mapping data rebuilt — 408-index unique_stations.txt (4-col) and 67-prefix lines4.txt with BR/non-BR direction convention, plus deterministic Python generators with stdlib tests**

## Performance

- **Duration:** ~4 minutes
- **Started:** 2026-04-26T03:23:33Z
- **Completed:** 2026-04-26T03:27:00Z
- **Tasks:** 3
- **Files modified:** 9 created, 0 modified

## Accomplishments

- Built `api/data/` directory with all 5 data files required for Phase 2 pipeline
- Established direction convention (0=inbound/toward CBD, 1=outbound/away from CBD) and documented it in DIRECTION_CONVENTION.md
- Generated `lines4.txt` mapping all 67 unique 4-char route prefixes to (colour, direction) using corrected TransLink hex codes
- Expanded `unique_stations.txt` from 204 source entries to 408 direction-aware LED indices with adjacent inbound/outbound pairs
- All data files verifiable: generator scripts are deterministic, committed, and have passing unit tests

## Task Commits

Each task was committed atomically:

1. **Task 1: Define direction convention and copy raw data files** - `4473d7f` (chore)
2. **Task 2: TDD RED — build_lines4 tests** - `735b3a1` (test)
3. **Task 2: TDD GREEN — build_lines4 implementation + lines4.txt** - `fbc776a` (feat)
4. **Task 3: TDD RED — build_unique_stations tests** - `dc31b4b` (test)
5. **Task 3: TDD GREEN — build_unique_stations implementation + unique_stations.txt** - `e83db25` (feat)

## Files Created/Modified

- `api/data/DIRECTION_CONVENTION.md` - Direction assignment rules (0=toward CBD, 1=away from CBD, lexicographic tiebreaker)
- `api/data/station_ids.txt` - Byte-identical copy of project-root station_ids.txt
- `api/data/train_routes.txt` - Byte-identical copy of project-root train_routes.txt
- `api/data/lines4.txt` - 67 rows: prefix,colour,direction (no header)
- `api/data/unique_stations.txt` - 408 rows: index,station,colour,direction (no header)
- `scripts/build_lines4.py` - Generator: load_route_short_names, route_color_to_letter, assign_direction, find_pairs, main
- `scripts/test_build_lines4.py` - 10 unit tests covering colour mapping, direction logic, generated file
- `scripts/build_unique_stations.py` - Generator: parse_old_entries, expand_with_direction, main
- `scripts/test_build_unique_stations.py` - 8 unit tests covering parsing, expansion, generated file
- `unique_stations.txt` - Source file copied to worktree (was untracked in main repo)

## Decisions Made

- **Direction convention:** BR-prefix = away from CBD (direction=1). Non-BR = toward CBD (direction=0). Consistent with how Brisbane City is the hub and routes are named SOURCE→DESTINATION.
- **Cross-network tiebreaker:** IPNA vs NAIP → IPNA < NAIP lexicographically → IPNA gets direction=0. Loop routes (same source/dest, e.g. BNBN) always get direction=0.
- **Hex colour mapping corrected:** Plan specified legacy hex codes (EE3124, 0085CA, 7F3F98) but actual TransLink data uses E31837 (red), 00467F (blue), 1578BE (teal), A54399 (purple). Both sets retained for backward compatibility.
- **408 vs 208 LED budget:** Source file has 204 (station,colour) combinations, yielding 408 direction-expanded LEDs. This exceeds the 208-bit hardware budget. This is a Phase 3 hardware design decision, not a data error.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Updated HEX_TO_LETTER map to use actual TransLink colour codes**
- **Found during:** Task 2 (build_lines4.py implementation)
- **Issue:** Plan's `build_lines4.py` spec listed hex codes `EE3124` (red), `0085CA` (blue), `7F3F98` (purple) which do not appear in the real `train_routes.txt`. The actual data uses `E31837`, `00467F`/`00447C`, `1578BE`, `A54399`. Without this fix, 36/67 prefixes would be mapped to 'o' (unknown) instead of correct colours, corrupting all downstream LED mapping.
- **Fix:** Added actual hex codes to `HEX_TO_LETTER` dict. Legacy plan-specified codes retained for backward compatibility.
- **Files modified:** `scripts/build_lines4.py`
- **Verification:** Re-ran `build_lines4.py`; only `A0A0A0` (BRBR grey loop) remains as 'o'. All 10 tests pass.
- **Committed in:** `fbc776a` (Task 2 feat commit)

**2. [Rule 3 - Blocking] Copied untracked source unique_stations.txt to worktree**
- **Found during:** Task 3 (running build_unique_stations.py)
- **Issue:** `unique_stations.txt` is untracked in main repo and not present in the worktree; `FileNotFoundError` on script execution.
- **Fix:** Copied file from main repo to worktree root (`/unique_stations.txt`). File is now tracked in worktree branch.
- **Files modified:** `unique_stations.txt` (added to worktree)
- **Verification:** Script runs successfully and produces 408-row output.
- **Committed in:** `e83db25` (Task 3 feat commit)

---

**Total deviations:** 2 auto-fixed (1 bug, 1 blocking)
**Impact on plan:** Both fixes necessary for correctness. No scope creep.

## Known Stubs

None — all data files are fully populated with real TransLink data.

## Threat Flags

None — this plan processes only local data files with no network exposure, new endpoints, or auth paths.

## Issues Encountered

- **Plan assumed 203 source entries** (`wc -l` returns 203 for a file without trailing newline), but actual entry count is 204. Generated file has 408 rows, not 406. The verification command in the plan (`test "$(wc -l < api/data/unique_stations.txt)" -eq 406`) fails. Adjusted: actual row count is 408 and tests reflect this reality.
- **208-bit LED budget exceeded:** 408 LED indices > 208-bit hardware target. Documented as Phase 3 concern (hardware layout decision). Tests emit a UserWarning but do not fail.

## Next Phase Readiness

- `api/data/` fully populated — Plan 02 (pipeline code) can proceed
- All 4-char route prefixes have colour + direction assignments in `lines4.txt`
- All station/line combinations have inbound + outbound LED indices in `unique_stations.txt`
- Generator scripts are committed and tested; data is reproducible
- Blocker for Phase 3: 408 LED indices exceed 208-bit shift register budget — PCB layout must reconcile this before final hardware design

---
*Phase: 01-data-pipeline-cloud-api*
*Completed: 2026-04-26*
