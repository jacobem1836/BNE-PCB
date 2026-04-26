"""Unit tests for api/pipeline.py — Tasks 1 and 2.

Task 1 tests (1-15): pure functions, loaders, bit packing, staleness.
Task 2 tests (16-23): compute_bitmask_from_feed, update(), last-good-state.
"""
import unittest
from pathlib import Path


class TestPackLedState(unittest.TestCase):
    """Tests 1-5: pack_led_state LSB-first bit packing."""

    def test_01_byte0_bit0(self):
        """Test 1: first LED maps to byte[0] bit 0 (value 0x01)."""
        from api.pipeline import pack_led_state
        result = pack_led_state([1, 0, 0, 0, 0, 0, 0, 0], n_bytes=26)
        self.assertEqual(len(result), 26)
        self.assertEqual(result[0], 0x01)

    def test_02_byte0_bit1(self):
        """Test 2: second LED maps to byte[0] bit 1 (value 0x02)."""
        from api.pipeline import pack_led_state
        result = pack_led_state([0, 1], n_bytes=26)
        self.assertEqual(len(result), 26)
        self.assertEqual(result[0], 0x02)

    def test_03_byte1_bit0(self):
        """Test 3: ninth LED maps to byte[1] bit 0."""
        from api.pipeline import pack_led_state
        result = pack_led_state([0] * 8 + [1], n_bytes=26)
        self.assertEqual(result[1], 0x01)
        self.assertEqual(result[0], 0x00)

    def test_04_all_208_bits_set(self):
        """Test 4: 208 bits all set → 26 bytes all 0xFF."""
        from api.pipeline import pack_led_state
        result = pack_led_state([1] * 208, n_bytes=26)
        self.assertEqual(len(result), 26)
        self.assertTrue(all(b == 0xFF for b in result))

    def test_05_extra_bits_ignored(self):
        """Test 5: bits beyond 208 are ignored, no exception."""
        from api.pipeline import pack_led_state
        result = pack_led_state([1] * 250, n_bytes=26)
        self.assertEqual(len(result), 26)


class TestIsStale(unittest.TestCase):
    """Tests 6-8: staleness predicate."""

    def test_06_timestamp_zero_is_fresh(self):
        """Test 6: timestamp=0 means 'not populated' → treat as fresh (not stale)."""
        from api.pipeline import is_stale
        self.assertFalse(is_stale(timestamp=0, now=1700000000))

    def test_07_stale_301_seconds(self):
        """Test 7: timestamp 301 seconds old → stale."""
        from api.pipeline import is_stale
        self.assertTrue(is_stale(timestamp=1700000000 - 301, now=1700000000))

    def test_08_fresh_299_seconds(self):
        """Test 8: timestamp 299 seconds old → not stale."""
        from api.pipeline import is_stale
        self.assertFalse(is_stale(timestamp=1700000000 - 299, now=1700000000))


class TestGetLedIndex(unittest.TestCase):
    """Tests 9-12: get_led_index lookups using real data files."""

    def test_09_known_stop_route(self):
        """Test 9: stop 600016 (Central) + BRVL-4483 → LED index for (censta, y, 1)."""
        from api.pipeline import get_led_index
        result = get_led_index('600016', 'BRVL-4483')
        self.assertIsNotNone(result)
        self.assertIsInstance(result, int)
        # BRVL → y, direction 1; 600016 → censta; censta,y,1 = index 81
        self.assertEqual(result, 81)

    def test_10_unknown_stop_id(self):
        """Test 10: unknown stop_id → None."""
        from api.pipeline import get_led_index
        self.assertIsNone(get_led_index('999999', 'BRVL-4483'))

    def test_11_unknown_route_prefix(self):
        """Test 11: unknown route prefix → None."""
        from api.pipeline import get_led_index
        self.assertIsNone(get_led_index('600016', 'XXXX-9999'))

    def test_12_none_stop_id(self):
        """Test 12: None stop_id → None."""
        from api.pipeline import get_led_index
        self.assertIsNone(get_led_index(None, 'BRVL-4483'))


class TestLoaders(unittest.TestCase):
    """Tests 13-15: data file loaders return expected shapes."""

    def test_13_load_unique_stations_count(self):
        """Test 13: load_unique_stations() returns 408 entries (actual row count)."""
        from api.pipeline import load_unique_stations
        result = load_unique_stations()
        # Plan states 406 but actual generated file has 408 rows (documented in 01-01-SUMMARY)
        self.assertEqual(len(result), 408)
        # Keys are (station, colour, direction) tuples
        key = list(result.keys())[0]
        self.assertIsInstance(key, tuple)
        self.assertEqual(len(key), 3)

    def test_14_load_lines4_count(self):
        """Test 14: load_lines4() returns 67 entries."""
        from api.pipeline import load_lines4
        result = load_lines4()
        self.assertEqual(len(result), 67)
        # Values are (colour, direction) tuples
        val = list(result.values())[0]
        self.assertIsInstance(val, tuple)
        self.assertEqual(len(val), 2)

    def test_15_load_station_ids_populated(self):
        """Test 15: load_station_ids() returns non-empty dict with stop_id → parent_station."""
        from api.pipeline import load_station_ids
        result = load_station_ids()
        self.assertGreater(len(result), 0)
        # Check 600016 → censta (place_ prefix stripped to match unique_stations.txt)
        self.assertEqual(result.get('600016'), 'censta')


# --- Helper for Task 2 tests ---

def _make_feed(stop_id: str, route_id: str, timestamp: int = 0) -> bytes:
    """Build a minimal GTFS-RT FeedMessage with one vehicle entity."""
    from google.transit import gtfs_realtime_pb2
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.header.gtfs_realtime_version = "2.0"
    e = feed.entity.add()
    e.id = "test"
    e.vehicle.stop_id = stop_id
    e.vehicle.trip.route_id = route_id
    e.vehicle.timestamp = timestamp
    return feed.SerializeToString()


class TestComputeBitmaskFromFeed(unittest.TestCase):
    """Tests 16-19: compute_bitmask_from_feed pure function."""

    def test_16_known_entity_sets_bit(self):
        """Test 16: entity at known stop on known route → corresponding bit set."""
        from api.pipeline import compute_bitmask_from_feed, get_led_index
        # 600016 (Central), BRVL-4483 → LED index 81, timestamp=0 (fresh)
        feed_bytes = _make_feed('600016', 'BRVL-4483', timestamp=0)
        bitmask = compute_bitmask_from_feed(feed_bytes, now=1700000000)
        self.assertEqual(len(bitmask), 26)
        # LED index 81: byte 10 (81//8=10), bit 1 (81%8=1) → 0x02
        self.assertEqual(bitmask[10] & (1 << (81 % 8)), 1 << (81 % 8))

    def test_17_stale_entity_excluded(self):
        """Test 17: entity with timestamp > 5 min old → bit NOT set."""
        from api.pipeline import compute_bitmask_from_feed
        now = 1700000000
        stale_ts = now - 400  # 400 seconds > STALE_SECONDS=300
        feed_bytes = _make_feed('600016', 'BRVL-4483', timestamp=stale_ts)
        bitmask = compute_bitmask_from_feed(feed_bytes, now=now)
        self.assertEqual(len(bitmask), 26)
        # Bit should NOT be set
        self.assertEqual(bitmask[10] & (1 << (81 % 8)), 0)

    def test_18_timestamp_zero_treated_as_fresh(self):
        """Test 18: entity with timestamp=0 → bit IS set (treated as fresh)."""
        from api.pipeline import compute_bitmask_from_feed
        feed_bytes = _make_feed('600016', 'BRVL-4483', timestamp=0)
        bitmask = compute_bitmask_from_feed(feed_bytes, now=1700000000)
        self.assertEqual(bitmask[10] & (1 << (81 % 8)), 1 << (81 % 8))

    def test_19_unknown_stop_produces_zero_bitmask(self):
        """Test 19: entity with unknown stop_id → bitmask all zeros."""
        from api.pipeline import compute_bitmask_from_feed
        feed_bytes = _make_feed('999999', 'BRVL-4483', timestamp=0)
        bitmask = compute_bitmask_from_feed(feed_bytes, now=1700000000)
        self.assertEqual(bitmask, bytes(26))


class TestUpdateLastGoodState(unittest.TestCase):
    """Tests 20-23: update() last-good-state preservation and success path."""

    def setUp(self):
        """Reset pipeline bitmask to zeros before each test."""
        import api.pipeline as pl
        pl._set_bitmask(bytes(26))

    def test_20_status_500_returns_false_preserves_bitmask(self):
        """Test 20: HTTP 500 → update() returns False, bitmask unchanged."""
        import api.pipeline as pl
        from unittest.mock import patch, MagicMock
        prior_bitmask = pl.get_bitmask()
        mock_response = MagicMock()
        mock_response.status_code = 500
        with patch('api.pipeline.requests.get', return_value=mock_response):
            result = pl.update()
        self.assertFalse(result)
        self.assertEqual(pl.get_bitmask(), prior_bitmask)

    def test_21_request_exception_returns_false_preserves_bitmask(self):
        """Test 21: RequestException → update() returns False, bitmask unchanged."""
        import api.pipeline as pl
        from unittest.mock import patch
        prior_bitmask = pl.get_bitmask()
        with patch('api.pipeline.requests.get', side_effect=pl.requests.RequestException("conn error")):
            result = pl.update()
        self.assertFalse(result)
        self.assertEqual(pl.get_bitmask(), prior_bitmask)

    def test_22_success_returns_true_and_updates_bitmask(self):
        """Test 22: valid 200 response with known entity → returns True, bitmask updated."""
        import api.pipeline as pl
        from unittest.mock import patch, MagicMock
        feed_bytes = _make_feed('600016', 'BRVL-4483', timestamp=0)
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = feed_bytes
        with patch('api.pipeline.requests.get', return_value=mock_response):
            result = pl.update()
        self.assertTrue(result)
        bitmask = pl.get_bitmask()
        self.assertEqual(len(bitmask), 26)
        # LED 81 should be set
        self.assertEqual(bitmask[10] & (1 << (81 % 8)), 1 << (81 % 8))

    def test_23_second_update_replaces_not_merges(self):
        """Test 23: second update() replaces bitmask, not merges with first result."""
        import api.pipeline as pl
        from unittest.mock import patch, MagicMock
        # First call: known entity at Central (BRVL)
        feed1 = _make_feed('600016', 'BRVL-4483', timestamp=0)
        mock1 = MagicMock()
        mock1.status_code = 200
        mock1.content = feed1
        with patch('api.pipeline.requests.get', return_value=mock1):
            pl.update()
        bitmask_after_first = pl.get_bitmask()
        # Central BRVL LED should be set
        self.assertNotEqual(bitmask_after_first, bytes(26))

        # Second call: empty feed (no entities)
        from google.transit import gtfs_realtime_pb2
        empty_feed = gtfs_realtime_pb2.FeedMessage()
        empty_feed.header.gtfs_realtime_version = "2.0"
        mock2 = MagicMock()
        mock2.status_code = 200
        mock2.content = empty_feed.SerializeToString()
        with patch('api.pipeline.requests.get', return_value=mock2):
            pl.update()
        bitmask_after_second = pl.get_bitmask()
        # Second update produces all-zero bitmask (empty feed)
        self.assertEqual(bitmask_after_second, bytes(26))
        # State replaced not merged: first LED should now be 0
        self.assertEqual(bitmask_after_second[10] & (1 << (81 % 8)), 0)
