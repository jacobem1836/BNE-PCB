"""Build api/data/lines4.txt — 4-char route prefix to (colour, direction) mapping.

Reads api/data/train_routes.txt and produces api/data/lines4.txt with no header:
    prefix,colour,direction

Direction convention is documented in api/data/DIRECTION_CONVENTION.md.
"""
import csv
import sys
import os


# Hex colour → single-letter code mapping.
# Covers both canonical hex values (from the plan) and actual values observed
# in train_routes.txt (which differ slightly in some cases).
COLOUR_MAP: dict[str, str] = {
    'FFC425': 'y',  # Gold Coast / Airport yellow
    'EE3124': 'r',  # Beenleigh / Ferny Grove red (canonical)
    'E31837': 'r',  # Beenleigh / Ferny Grove red (observed in data)
    '0085CA': 'b',  # Cleveland / Shorncliffe blue (canonical)
    '00447C': 'b',  # Cleveland / Shorncliffe blue (observed in data)
    '00467F': 'b',  # Cleveland / Shorncliffe blue (variant observed)
    '1578BE': 'b',  # Shorncliffe blue (variant)
    '008752': 'g',  # Caboolture / Sunshine Coast green
    '7F3F98': 'p',  # Springfield / Ipswich purple (canonical)
    'A54399': 't',  # Springfield / Redcliffe teal (observed — maps to 't')
    'A0A0A0': 'o',  # Unknown / other
}


def route_color_to_letter(hex_color: str) -> str:
    """Map a hex colour string to a single-letter colour code.

    Falls back to 'o' (other) for unknown hex values and prints a warning.
    """
    result = COLOUR_MAP.get(hex_color.upper())
    if result is None:
        print(f"WARNING: Unknown hex colour '{hex_color}' — mapping to 'o'", file=sys.stderr)
        result = 'o'
    return result


def assign_direction(prefix: str, forward_paired_with: str | None) -> int:
    """Assign direction value per DIRECTION_CONVENTION.md.

    Returns:
        0 — train heading TOWARD Brisbane CBD (or loop/tiebreaker)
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
    # Both or neither start with BR — lexicographic tiebreaker
    return 0 if prefix < forward_paired_with else 1


def load_route_short_names(path: str) -> dict[str, str]:
    """Load {prefix4: route_color_hex} from train_routes.txt.

    Skips the header row. Deduplicates by route_short_name, taking the first
    observed route_color per prefix.
    """
    result: dict[str, str] = {}
    with open(path, 'r') as f:
        reader = csv.reader(f)
        next(reader)  # skip header
        for row in reader:
            if not row:
                continue
            prefix = row[1].strip()   # route_short_name
            colour_hex = row[6].strip()  # route_color
            if prefix and prefix not in result:
                result[prefix] = colour_hex
    return result


def find_pairs(prefixes: set[str]) -> dict[str, str | None]:
    """For each prefix XXYY, find its reverse YYXX if present in the set.

    Returns {prefix: reverse_or_None}.
    """
    result: dict[str, str | None] = {}
    for prefix in prefixes:
        if len(prefix) == 4:
            reverse = prefix[2:4] + prefix[0:2]
            result[prefix] = reverse if reverse in prefixes else None
        else:
            result[prefix] = None
    return result


def main() -> None:
    """Read train_routes.txt, build lines4.txt."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)
    input_path = os.path.join(repo_root, 'api', 'data', 'train_routes.txt')
    output_path = os.path.join(repo_root, 'api', 'data', 'lines4.txt')

    prefix_to_hex = load_route_short_names(input_path)
    prefixes = set(prefix_to_hex.keys())
    pairs = find_pairs(prefixes)

    rows: list[tuple[str, str, int]] = []
    for prefix in sorted(prefixes):
        colour = route_color_to_letter(prefix_to_hex[prefix])
        direction = assign_direction(prefix, pairs[prefix])
        rows.append((prefix, colour, direction))

    with open(output_path, 'w', newline='') as f:
        for prefix, colour, direction in rows:
            f.write(f"{prefix},{colour},{direction}\n")

    print(f"Wrote {len(rows)} rows to {output_path}", file=sys.stderr)


if __name__ == '__main__':
    main()
