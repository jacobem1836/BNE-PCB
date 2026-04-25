# Phase 1: Data Pipeline + Cloud API - Context

**Gathered:** 2026-04-25
**Status:** Ready for planning

<domain>
## Phase Boundary

Build the cloud-hosted API that serves a 26-byte LED bitmask computed from live TransLink GTFS-RT data. Includes direction-aware LED mapping, staleness filtering, and fault tolerance (last-good-state on API failure). Deployed to Fly.io for 24/7 availability. ESP32 firmware and PCB are out of scope for this phase.

</domain>

<decisions>
## Implementation Decisions

### Direction Detection
- **D-01:** Direction is implicit in the route_id prefix — each route is already directional by definition (e.g. "Brisbane→Airport" and "Airport→Brisbane" are distinct prefixes). No direction_id cross-reference against trips.txt is needed.
- **D-02:** Extend the `LINES` mapping from `route_prefix → colour` to `route_prefix → (colour, direction)` where direction is 0 or 1.
- **D-03:** Rebuild `unique_stations.txt` with a direction column. Lookup key becomes `(station_id, colour, direction)`. Two LED indices per station per line, one per direction. Total ~202 LEDs across 26 bytes (208 bits).

### "Train at Station" Rule
- **D-04:** An LED bit is set to 1 whenever the vehicle entity reports a `stop_id` that maps to a known station/line/direction combination — regardless of `current_status` (STOPPED_AT, IN_TRANSIT_TO, INCOMING_AT). This preserves existing behaviour and gives a well-populated display since trains spend most time in transit.

### Staleness Filtering
- **D-05:** Suppress LED bits for vehicle entities where the individual entity timestamp is >5 minutes old (DATA-06). This check applies per-entity, not to the whole feed.
- **D-06:** On TransLink API failure (non-200 or network error), retain the last successfully computed bitmask and serve it — do not return an error or zeroed bytes (DATA-07, API-03).

### Cloud Hosting
- **D-07:** Deploy to Fly.io free tier. Always-on shared VM (no cold starts). ESP32 polling every 30s keeps the service warm regardless.

### API Tech Stack
- **D-08:** Flask + gunicorn. Single endpoint `GET /leds` returning 26 raw bytes (`Content-Type: application/octet-stream`). No async layer needed for one endpoint. Deployed as a Dockerfile on Fly.io.

### Claude's Discretion
- Flask app structure (single file vs package)
- Gunicorn worker count and config
- Fly.io `fly.toml` configuration details
- Bit ordering within each byte of the bitmask
- How to package/import the existing pipeline code into the Flask app

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — Full requirement list; Phase 1 covers DATA-01 through DATA-07 and API-01 through API-03
- `.planning/ROADMAP.md` — Phase 1 success criteria (26-byte bitmask, stale suppression, last-good-state, public endpoint)

### Existing Code
- `processoptions.py` — Current GTFS-RT fetch + LED state logic; `update()` function is the core to extend
- `get_led.py` — Alternative LED lookup implementation; `get_led_index(stop_id, route_id)` pattern
- `unique_stations.txt` — Current LED index mapping (203 entries, no direction column — needs rebuilding)
- `station_ids.txt` — stop_id → parent_station mapping

No external API specs — TransLink GTFS-RT is standard protobuf format via `google.transit.gtfs_realtime_pb2`.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `processoptions.py:update()` — Fetches GTFS-RT, parses protobuf, populates `led_state` list. Extend this to add direction lookup and staleness filtering rather than rewriting.
- `processoptions.py:get_colour()` — Route prefix extraction logic; extend to return `(colour, direction)` tuple.
- `processoptions.py:load_station_ids()` / `load_unique_stations()` — File loaders; update `load_unique_stations()` to read the direction column.
- `get_led.py:load_train_routes()` — Alternative colour lookup via `route_color` hex; may be more robust than prefix-based matching for edge cases.

### Established Patterns
- Module-level constants for lookup tables (`LINES`, `LEDS`, `COMBO_TO_LED`) — keep this pattern; extend `LINES` to map prefix → `(colour, direction)`.
- `led_state` as a flat list of 0/1 integers — pack this into bytes for the API response: `bytes(led_state_packed)` after bit-packing 8 LEDs per byte.
- Global `led_state` updated by `update()` — Flask endpoint reads this global; background thread calls `update()` on 30s interval.

### Integration Points
- Flask app wraps the existing pipeline: import the pipeline module, run `update()` in a background thread, serve `led_state` via `GET /leds`.
- `unique_stations.txt` is the data file that needs rebuilding before any code changes — it's the source of truth for LED indices.

</code_context>

<specifics>
## Specific Ideas

- The 26-byte bitmask: 26 shift registers × 8 bits = 208 bits. ~202 LEDs used, 6 bits unused/padding. Bit ordering should match the physical shift register chain order (defined in Phase 3) — for Phase 1, establish a consistent ordering and document it.
- Background polling thread in Flask: use `threading.Thread(target=poll_loop, daemon=True)` started at app init. Daemon thread exits cleanly when Flask shuts down.

</specifics>

<deferred>
## Deferred Ideas

- Solid vs blink LED states (STOPPED_AT vs IN_TRANSIT_TO distinction) — v2 requirement DISP-02, Phase 2 or later
- OTA firmware updates — FIRM-07, Phase 2
- Brightness / night mode — v2 DISP-01/DISP-02, Phase 3 or later

None of the above affect Phase 1 scope.

</deferred>

---

*Phase: 01-data-pipeline-cloud-api*
*Context gathered: 2026-04-25*
