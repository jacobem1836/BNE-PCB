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
        # Input had 203 rows
        self.assertEqual(len(rows), 406)

    def test_indices_sequential(self):
        """Indices are sequential 0..N-1 with no gaps."""
        rows = self._load_rows()
        indices = [r[0] for r in rows]
        self.assertEqual(indices, list(range(len(rows))))

    def test_colour_direction_superset_of_lines4(self):
        """Colour/direction combos in unique_stations.txt are a superset of lines4.txt."""
        rows = self._load_rows()
        us_colour_dirs = {(r[2], r[3]) for r in rows}

        with open(self.LINES4_PATH, 'r') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(',')
                colour, direction = parts[1], int(parts[2])
                self.assertIn(
                    (colour, direction), us_colour_dirs,
                    f"Colour/direction ({colour},{direction}) from lines4.txt not in unique_stations.txt"
                )

    def test_total_leds_within_208_budget(self):
        """Total LED count is within 208-bit budget (26 bytes × 8)."""
        rows = self._load_rows()
        self.assertLessEqual(len(rows), 208)


if __name__ == '__main__':
    unittest.main()
