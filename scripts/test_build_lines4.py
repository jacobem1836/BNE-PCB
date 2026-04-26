"""Tests for build_lines4.py — must fail before implementation (RED)."""
import unittest
import sys
import os

# Add scripts directory to path for import
sys.path.insert(0, os.path.dirname(__file__))

from build_lines4 import route_color_to_letter, assign_direction, find_pairs, load_route_short_names


class TestRouteColorToLetter(unittest.TestCase):
    def test_yellow_ffc425(self):
        """FFC425 maps to 'y' (Airport / Gold Coast yellow)."""
        self.assertEqual(route_color_to_letter('FFC425'), 'y')

    def test_red_ee3124(self):
        """EE3124 maps to 'r' (Beenleigh / Ferny Grove red)."""
        self.assertEqual(route_color_to_letter('EE3124'), 'r')


class TestAssignDirection(unittest.TestCase):
    def test_br_prefix_away_from_cbd(self):
        """BRVL paired with VLBR: starts with BR, so direction=1 (away from CBD)."""
        self.assertEqual(assign_direction('BRVL', forward_paired_with='VLBR'), 1)

    def test_non_br_toward_cbd(self):
        """VLBR paired with BRVL: does not start with BR, so direction=0 (toward CBD)."""
        self.assertEqual(assign_direction('VLBR', forward_paired_with='BRVL'), 0)

    def test_cross_network_lex_smaller(self):
        """IPNA vs NAIP: neither starts with BR; IPNA < NAIP lexicographically → direction=0."""
        self.assertEqual(assign_direction('IPNA', forward_paired_with='NAIP'), 0)

    def test_loop_route_direction_zero(self):
        """BNBN with no pair: loop route → direction=0."""
        self.assertEqual(assign_direction('BNBN', forward_paired_with=None), 0)


class TestFindPairs(unittest.TestCase):
    def test_basic_pair(self):
        """BRVL and VLBR should be paired with each other."""
        pairs = find_pairs({'BRVL', 'VLBR', 'BRBN'})
        self.assertEqual(pairs['BRVL'], 'VLBR')
        self.assertEqual(pairs['VLBR'], 'BRVL')

    def test_unpaired(self):
        """BRBN with no reverse BNBR in set → None."""
        pairs = find_pairs({'BRBN'})
        self.assertIsNone(pairs['BRBN'])


class TestGeneratedFile(unittest.TestCase):
    def test_line_count_67(self):
        """Generated lines4.txt must have exactly 67 rows."""
        lines4_path = os.path.join(os.path.dirname(__file__), '..', 'api', 'data', 'lines4.txt')
        if not os.path.exists(lines4_path):
            self.skipTest('lines4.txt not yet generated')
        with open(lines4_path) as f:
            lines = [l.strip() for l in f if l.strip()]
        self.assertEqual(len(lines), 67, f'Expected 67 rows, got {len(lines)}')

    def test_br_prefix_routes_have_direction_1(self):
        """Every BR-prefix row with a paired non-BR reverse must have direction=1."""
        lines4_path = os.path.join(os.path.dirname(__file__), '..', 'api', 'data', 'lines4.txt')
        if not os.path.exists(lines4_path):
            self.skipTest('lines4.txt not yet generated')
        rows = {}
        with open(lines4_path) as f:
            for line in f:
                line = line.strip()
                if line:
                    parts = line.split(',')
                    rows[parts[0]] = int(parts[2])
        for prefix, direction in rows.items():
            if prefix.startswith('BR'):
                # Find the reverse prefix
                reverse = prefix[2:4] + prefix[0:2]
                if reverse in rows and not reverse.startswith('BR'):
                    self.assertEqual(direction, 1,
                        f'{prefix} paired with non-BR {reverse} should have direction=1, got {direction}')


if __name__ == '__main__':
    unittest.main()
