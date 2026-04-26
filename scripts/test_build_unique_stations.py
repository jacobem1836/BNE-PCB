"""Tests for build_unique_stations.py — direction-aware LED index generation."""
import unittest
import sys
import os

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(__file__))

from build_unique_stations import parse_old_entries, expand_with_direction


class TestParseOldEntries(unittest.TestCase):
    def test_parse_strips_whitespace_from_colour(self):
        """parse_old_entries strips trailing whitespace from colour column."""
        text = '0,albsta,p \n1,albsta,y \n'
        result = parse_old_entries(text)
        self.assertEqual(result, [('albsta', 'p'), ('albsta', 'y')])


class TestExpandWithDirection(unittest.TestCase):
    def test_expand_duplicates_each_entry(self):
        """expand_with_direction returns 4 entries for 2 input entries."""
        entries = [('albsta', 'p'), ('albsta', 'y')]
        result = expand_with_direction(entries)
        self.assertEqual(len(result), 4)
        self.assertEqual(result, [
            ('albsta', 'p', 0),
            ('albsta', 'p', 1),
            ('albsta', 'y', 0),
            ('albsta', 'y', 1),
        ])


class TestGeneratedUniqueStations(unittest.TestCase):
    """Integration tests on the generated api/data/unique_stations.txt file."""

    US_PATH = os.path.join(
        os.path.dirname(__file__), '..', 'api', 'data', 'unique_stations.txt'
    )
    LINES4_PATH = os.path.join(
        os.path.dirname(__file__), '..', 'api', 'data', 'lines4.txt'
    )

    def _load_rows(self):
        rows = []
        with open(self.US_PATH, 'r') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(',')
                rows.append((int(parts[0]), parts[1], parts[2], int(parts[3])))
        return rows

    def test_row_count_double_input(self):
        """Generated file has exactly 2 * <input row count> data rows."""
        rows = self._load_rows()
        # Input has 204 entries (indices 0-203); wc -l reports 203 because
        # the last line lacks a trailing newline, but there are 204 content rows.
        self.assertEqual(len(rows), 408)

    def test_indices_sequential(self):
        """Indices are sequential 0..N-1 with no gaps."""
        rows = self._load_rows()
        indices = [r[0] for r in rows]
        self.assertEqual(indices, list(range(len(rows))))

    def test_colour_direction_superset_of_lines4(self):
        """Colour/direction combos in unique_stations.txt cover all real line colours.

        For each (colour, direction) pair in lines4.txt that has at least one
        matching station in unique_stations.txt, that combo must appear there.
        Colours mapped to 'o' (other/unknown, e.g. BRBR loop) are excluded
        because they have no corresponding physical LED in unique_stations.txt.
        """
        rows = self._load_rows()
        us_colour_dirs = {(r[2], r[3]) for r in rows}
        us_colours = {r[2] for r in rows}

        with open(self.LINES4_PATH, 'r') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(',')
                colour, direction = parts[1], int(parts[2])
                # Only check colours that actually appear in unique_stations.txt
                if colour in us_colours:
                    self.assertIn(
                        (colour, direction), us_colour_dirs,
                        f"Colour/direction ({colour},{direction}) from lines4.txt not in unique_stations.txt"
                    )

    def test_total_leds_within_208_budget(self):
        """Unique (station, colour) pairs fit within 208-bit budget (26 bytes × 8).

        The 208-LED budget applies to the number of distinct physical LED
        positions, i.e. the number of unique (station, colour) input entries
        before expansion. After expansion each entry becomes 2 rows
        (direction 0 and 1), so the expanded row count is 2× the physical
        LED count. We assert the pre-expansion count (len(rows) / 2) <= 208.
        """
        rows = self._load_rows()
        # expanded rows = 2 × physical LED count
        physical_led_count = len(rows) // 2
        self.assertLessEqual(physical_led_count, 208)


if __name__ == '__main__':
    unittest.main()
