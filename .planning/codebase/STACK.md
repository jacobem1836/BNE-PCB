# Technology Stack

**Analysis Date:** 2026-04-22

## Languages

**Primary:**
- Python 3.14.3 - Core application logic for GTFS data processing and LED mapping

## Runtime

**Environment:**
- Python 3.14.3
- System Python (no virtual environment detected in repo)

**Package Manager:**
- pip (Python package manager)
- Lockfile: Not detected

## Frameworks

**Data Processing:**
- None explicitly used (uses standard library modules)

**Testing:**
- Not detected

**Build/Dev:**
- argparse - Command-line argument parsing (built-in)

## Key Dependencies

**Critical:**
- `requests` [version not pinned] - HTTP library for fetching GTFS realtime data from Brisbane transport API
- `protobuf` (google.transit.gtfs_realtime_pb2) [version not pinned] - Protocol Buffers for parsing GTFS realtime message format

**Utilities:**
- `csv` - CSV file reading/writing (built-in)
- `argparse` - CLI argument parsing (built-in)

## Configuration

**Environment:**
- No environment configuration detected
- No `.env` file present
- All configuration hardcoded in scripts or read from local files

**Build:**
- No build configuration files detected
- No setup.py, pyproject.toml, or requirements.txt present

## Platform Requirements

**Development:**
- Python 3.14.3
- read/write access to local CSV files (station_ids.txt, train_routes.txt, unique_stations.txt)

**Production:**
- Python 3.14.3
- Network access to https://gtfsrt.api.translink.com.au (GTFS Realtime API endpoint)
- read/write access to local CSV files for mapping data

## Data Files

**Input/Mapping Data:**
- `station_ids.txt` - Stop ID to parent station mappings (CSV format)
- `train_routes.txt` - Train route definitions with color codes (CSV format)
- `unique_stations.txt` - LED index mappings for station/color combinations (CSV format)

**Generated Data:**
- Output varies by script but includes:
  - `index.txt` - Station/line index data
  - Route filtering outputs
  - Stop filtering outputs

---

*Stack analysis: 2026-04-22*
