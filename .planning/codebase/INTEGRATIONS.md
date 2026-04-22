# External Integrations

**Analysis Date:** 2026-04-22

## APIs & External Services

**GTFS Realtime (Brisbane Transport):**
- TransLink GTFS Realtime API - Real-time train position and stop data
  - SDK/Client: `requests` library + `google.transit.gtfs_realtime_pb2` (Protocol Buffers)
  - Endpoint: `https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail`
  - Auth: None (public API)
  - Data Format: Protocol Buffer (binary)
  - Usage: Fetching current train positions, route IDs, and stop information

**GTFS Static Data (TransLink):**
- TransLink GTFS Static feed (imported locally as CSV files)
  - Source: Train routes and stops data (reference in `train_routes.txt`, `station_ids.txt`)
  - Format: CSV files with GTFS standard schema
  - Usage: Station/stop mappings, route color codes, line definitions

## Data Storage

**Databases:**
- None detected - Project uses local CSV files only

**File Storage:**
- Local filesystem
  - Connection: Direct file I/O
  - Format: CSV (comma-separated values)
  - Files: `station_ids.txt`, `train_routes.txt`, `unique_stations.txt`, `index.txt`

**Caching:**
- None detected

## Authentication & Identity

**Auth Provider:**
- None required - All integrations are public/unauthenticated

## Monitoring & Observability

**Error Tracking:**
- None detected

**Logs:**
- Basic print statements for debugging (`print()` in all scripts)
- No structured logging framework

## CI/CD & Deployment

**Hosting:**
- Not applicable - Standalone Python scripts

**CI Pipeline:**
- None detected

## Environment Configuration

**Required env vars:**
- None detected
- No environment variables used

**Secrets location:**
- Not applicable - No secrets/API keys required

## Webhooks & Callbacks

**Incoming:**
- None detected

**Outgoing:**
- None detected

## Data Flow

**GTFS Realtime Processing:**
1. Script fetches GTFS Realtime data from TransLink API endpoint
2. Protocol Buffer message parsed using `google.transit.gtfs_realtime_pb2`
3. Vehicle/route/stop information extracted from feed
4. Local CSV files provide mapping context (station IDs, routes, LED indices)
5. Matches stop_id + route_id to station + color combination
6. Returns LED index for hardware display

**Route & Stop Filtering:**
1. Raw GTFS data (CSV) loaded via filters
2. Routes filtered by route_type == 2 (train lines)
3. Stops filtered by name containing 'station' and 'platform'
4. Filtered results exported as new CSV files

---

*Integration audit: 2026-04-22*
