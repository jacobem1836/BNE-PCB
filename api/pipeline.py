"""SEQ train tracker data pipeline.

Implements DATA-01 through DATA-07:
- GTFS-RT poll every 30s
- 4-char prefix -> (colour, direction) lookup
- per-entity staleness filter (5 min)
- last-good bitmask preserved on fetch failure
- 26-byte LED bitmask via LSB-first bit packing
"""
import csv
import threading
import time
from pathlib import Path
from typing import Optional

import requests
from google.transit import gtfs_realtime_pb2

# --- Constants ---
GTFS_URL = "https://gtfsrt.api.translink.com.au/api/realtime/SEQ/VehiclePositions/Rail"
STALE_SECONDS = 300
POLL_INTERVAL = 30
BITMASK_BYTES = 26
DATA_DIR = Path(__file__).parent / "data"


# --- Loaders ---

def load_station_ids(path: Path = DATA_DIR / "station_ids.txt") -> dict:
    """Return {stop_id: parent_station}. Reads CSV with header.

    Strips the 'place_' prefix from parent_station values so they match
    the station IDs stored in unique_stations.txt (e.g. 'place_censta' -> 'censta').
    """
    result = {}
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            stop_id = row.get('stop_id', '').strip()
            parent = row.get('parent_station', '').strip()
            if stop_id and parent:
                # Strip 'place_' prefix to match unique_stations.txt identifiers
                result[stop_id] = parent.replace('place_', '')
    return result


def load_unique_stations(path: Path = DATA_DIR / "unique_stations.txt") -> dict:
    """Return {(station, colour, direction): led_index}. CSV, no header."""
    result = {}
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 4:
                continue
            idx, station, colour, direction = row[0], row[1], row[2], row[3]
            result[(station.strip(), colour.strip(), int(direction.strip()))] = int(idx.strip())
    return result


def load_lines4(path: Path = DATA_DIR / "lines4.txt") -> dict:
    """Return {prefix4: (colour, direction)}. CSV, no header."""
    result = {}
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 3:
                continue
            prefix, colour, direction = row[0], row[1], row[2]
            result[prefix.strip()] = (colour.strip(), int(direction.strip()))
    return result


# Module-level loaded data (loaded once at import).
STOP_TO_STATION: dict = load_station_ids()
STATION_TO_LED: dict = load_unique_stations()
LINES4: dict = load_lines4()
LED_COUNT = max(STATION_TO_LED.values()) + 1 if STATION_TO_LED else 0


# --- Pure helpers ---

def is_stale(timestamp: int, now: Optional[float] = None) -> bool:
    """Return True if timestamp > 0 AND timestamp < now - STALE_SECONDS.

    timestamp == 0 means 'not populated' — treat as fresh per Pitfall 5.
    """
    if not timestamp:
        return False
    if now is None:
        now = time.time()
    return timestamp < (now - STALE_SECONDS)


def get_led_index(stop_id: Optional[str], route_id: Optional[str]) -> Optional[int]:
    """Resolve (stop_id, route_id) -> LED index, or None if any lookup fails."""
    if not stop_id or not route_id or len(route_id) < 4:
        return None
    station = STOP_TO_STATION.get(stop_id)
    if station is None:
        return None
    prefix = route_id[:4]
    cd = LINES4.get(prefix)
    if cd is None:
        return None
    colour, direction = cd
    return STATION_TO_LED.get((station, colour, direction))


def pack_led_state(led_state: list, n_bytes: int = BITMASK_BYTES) -> bytes:
    """Pack into LSB-first bitmask. Bits beyond n_bytes*8 are ignored."""
    result = bytearray(n_bytes)
    for i, bit in enumerate(led_state):
        if bit and i < n_bytes * 8:
            result[i // 8] |= (1 << (i % 8))
    return bytes(result)


# --- State ---
_lock = threading.Lock()
_bitmask = bytes(BITMASK_BYTES)


def get_bitmask() -> bytes:
    """Return the current LED bitmask (26 bytes). Thread-safe."""
    with _lock:
        return _bitmask


def _set_bitmask(data: bytes) -> None:
    """Replace the global bitmask. Thread-safe."""
    global _bitmask
    with _lock:
        _bitmask = data


def compute_bitmask_from_feed(feed_bytes: bytes, now: Optional[float] = None) -> bytes:
    """Pure function: parse protobuf, apply staleness, build bitmask.

    Separated from update() for testability (no HTTP).
    """
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(feed_bytes)
    led_state = [0] * LED_COUNT
    for entity in feed.entity:
        if not entity.HasField('vehicle'):
            continue
        v = entity.vehicle
        if is_stale(v.timestamp, now):
            continue
        stop_id = v.stop_id if v.HasField('stop_id') else None
        route_id = v.trip.route_id if v.HasField('trip') and v.trip.HasField('route_id') else None
        idx = get_led_index(stop_id, route_id)
        if idx is not None:
            led_state[idx] = 1
    return pack_led_state(led_state, BITMASK_BYTES)


def update() -> bool:
    """Fetch GTFS-RT, compute bitmask, replace global on success.

    Returns True on success, False on failure. On failure the previous
    bitmask is PRESERVED (DATA-07).
    """
    try:
        response = requests.get(GTFS_URL, timeout=10)
    except requests.RequestException:
        return False
    if response.status_code != 200:
        return False
    try:
        new_bitmask = compute_bitmask_from_feed(response.content)
    except Exception:
        # Malformed protobuf — preserve last-good
        return False
    _set_bitmask(new_bitmask)
    return True


def start_polling(interval: int = POLL_INTERVAL) -> threading.Thread:
    """Launch a daemon thread that calls update() forever every `interval` seconds."""
    def loop():
        while True:
            update()
            time.sleep(interval)
    t = threading.Thread(target=loop, daemon=True, name="gtfs-poller")
    t.start()
    return t
