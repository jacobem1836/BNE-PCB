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
