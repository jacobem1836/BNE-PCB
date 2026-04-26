"""Tests for build_lines4.py — direction-aware route prefix mapping."""
import unittest
import sys
import os
import csv
import io

# Add scripts directory to path so we can import the module
sys.path.insert(0, os.path.dirname(__file__))

from build_lines4 import route_color_to_letter, assign_direction


class TestRouteColorToLetter(unittest.TestCase):
    def test_yellow_airport_line(self):
        """FFC425 returns 'y' (yellow / Airport line)."""
        self.assertEqual(route_color_to_letter('FFC425'), 'y')

    def test_red_beenleigh_ferny_grove(self):
        """E31837 returns 'r' (red)."""
        self.assertEqual(route_color_to_letter('E31837'), 'r')


class TestAssignDirection(unittest.TestCase):
    def test_br_prefix_away_from_cbd(self):
        """BRVL paired with VLBR returns direction=1 (BR* = away from CBD)."""
        self.assertEqual(assign_direction('BRVL', forward_paired_with='VLBR'), 1)

    def test_non_br_prefix_toward_cbd(self):
        """VLBR paired with BRVL returns direction=0 (not BR* = toward CBD)."""
        self.assertEqual(assign_direction('VLBR', forward_paired_with='BRVL'), 0)

    def test_cross_network_lex_smaller(self):
        """IPNA paired with NAIP returns direction=0 (lexicographically smaller)."""
        self.assertEqual(assign_direction('IPNA', forward_paired_with='NAIP'), 0)

    def test_loop_route_no_pair(self):
        """BNBN with no pair returns direction=0 (loop route)."""
        self.assertEqual(assign_direction('BNBN', forward_paired_with=None), 0)


class TestGeneratedLines4(unittest.TestCase):
    """Integration tests on the generated api/data/lines4.txt file."""

    LINES4_PATH = os.path.join(
        os.path.dirname(__file__), '..', 'api', 'data', 'lines4.txt'
    )

    def _load_lines4(self):
        """Load lines4.txt as dict {prefix: (colour, direction)}."""
        rows = {}
        with open(self.LINES4_PATH, 'r') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(',')
                prefix, colour, direction = parts[0], parts[1], int(parts[2])
                rows[prefix] = (colour, direction)
        return rows

    def test_row_count_67(self):
        """Generated lines4.txt has exactly 67 unique 4-char prefix rows."""
        with open(self.LINES4_PATH, 'r') as f:
            lines = [l for l in f if l.strip()]
        self.assertEqual(len(lines), 67)

    def test_br_prefixes_have_direction_1_when_paired(self):
        """Every prefix starting with BR that has a paired non-BR reverse gets direction=1."""
        rows = self._load_lines4()
        for prefix, (colour, direction) in rows.items():
            if prefix.startswith('BR'):
                # Find the reverse
                reverse = prefix[2:4] + prefix[0:2]
                if reverse in rows and not reverse.startswith('BR'):
                    self.assertEqual(
                        direction, 1,
                        f"BR prefix {prefix} should have direction=1 but got {direction}"
                    )


if __name__ == '__main__':
    unittest.main()
