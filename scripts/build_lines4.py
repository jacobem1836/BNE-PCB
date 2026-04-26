"""
Generate api/data/lines4.txt — maps every 4-char route prefix to (colour, direction).

Direction convention: see api/data/DIRECTION_CONVENTION.md
"""
import csv
import os
import sys
from typing import Optional


# Hex colour → single-letter code mapping (derived from actual train_routes.txt data)
# Codes match processoptions.py convention and unique_stations.txt colour values.
HEX_TO_LETTER: dict[str, str] = {
    'FFC425': 'y',  # Airport / Gold Coast yellow
    'E31837': 'r',  # Beenleigh / Ferny Grove red
    '00467F': 'b',  # Cleveland / Shorncliffe blue
    '00447C': 'b',  # Airport-Cleveland cross routes (similar blue shade)
    '008752': 'g',  # Caboolture / Sunshine Coast / Ipswich green
    '1578BE': 't',  # Springfield / Redcliffe Peninsula teal
    'A54399': 'p',  # Doomben purple
    # Legacy / plan-specified codes kept for backward compatibility
    'EE3124': 'r',  # alternate red (plan-specified, not in current data)
    '0085CA': 'b',  # alternate blue (plan-specified, not in current data)
    '7F3F98': 'p',  # alternate purple (plan-specified, not in current data)
}


def load_route_short_names(path: str) -> dict[str, str]:
    """Return {prefix4: route_color_hex} from train_routes.txt.

    Skips the header row. Deduplicates by route_short_name, taking the first
    observed route_color per prefix.
    """
    result: dict[str, str] = {}
    with open(path, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            prefix = row['route_short_name'].strip()
            colour = row['route_color'].strip()
            if prefix and prefix not in result:
                result[prefix] = colour
    return result


def route_color_to_letter(hex_color: str) -> str:
    """Map a route_color hex string to a single-letter colour code.

    Unknown colours map to 'o' (other/orange) with a stderr warning.
    """
    letter = HEX_TO_LETTER.get(hex_color.upper())
    if letter is None:
        print(f'WARNING: unknown colour hex {hex_color!r} — mapping to "o"', file=sys.stderr)
        return 'o'
    return letter


def assign_direction(prefix: str, forward_paired_with: Optional[str]) -> int:
    """Assign a direction value per DIRECTION_CONVENTION.md.

    Returns:
        0 — train heading TOWARD Brisbane CBD (or loop / lex-smaller of cross-network pair)
        1 — train heading AWAY FROM Brisbane CBD
    """
    # Loop route or no pair
    if forward_paired_with is None or prefix == forward_paired_with:
        return 0

    prefix_is_br = prefix.startswith('BR')
    pair_is_br = forward_paired_with.startswith('BR')

    if prefix_is_br and not pair_is_br:
        return 1
    if pair_is_br and not prefix_is_br:
        return 0
    # Neither or both start with BR — use lexicographic tiebreaker
    return 0 if prefix < forward_paired_with else 1


def find_pairs(prefixes: set[str]) -> dict[str, Optional[str]]:
    """For each prefix XXYY, find its reverse YYXX if present in the set.

    Returns {prefix: reverse_or_None}.
    """
    pairs: dict[str, Optional[str]] = {}
    for prefix in prefixes:
        if len(prefix) == 4:
            reverse = prefix[2:4] + prefix[0:2]
            pairs[prefix] = reverse if reverse in prefixes and reverse != prefix else None
        else:
            pairs[prefix] = None
    return pairs


def main() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)
    routes_path = os.path.join(repo_root, 'api', 'data', 'train_routes.txt')
    output_path = os.path.join(repo_root, 'api', 'data', 'lines4.txt')

    prefix_to_hex = load_route_short_names(routes_path)
    prefixes = set(prefix_to_hex.keys())
    pairs = find_pairs(prefixes)

    rows: list[tuple[str, str, int]] = []
    for prefix in sorted(prefixes):
        colour_letter = route_color_to_letter(prefix_to_hex[prefix])
        direction = assign_direction(prefix, pairs[prefix])
        rows.append((prefix, colour_letter, direction))

    with open(output_path, 'w', newline='') as f:
        for prefix, colour, direction in rows:
            f.write(f'{prefix},{colour},{direction}\n')

    print(f'Wrote {len(rows)} rows to {output_path}')


if __name__ == '__main__':
    main()
