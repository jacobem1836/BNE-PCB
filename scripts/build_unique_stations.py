"""Build api/data/unique_stations.txt — direction-aware LED index table.

Reads the original unique_stations.txt from the project root (3-column format)
and expands each (station, colour) entry into two rows: one for direction=0
(toward CBD) and one for direction=1 (away from CBD).

Output format (no header):
    index,station,colour,direction
"""
import os
import sys


def parse_old_entries(text: str) -> list[tuple[str, str]]:
    """Parse original unique_stations.txt content.

    Strips whitespace from all columns. Returns [(station, colour), ...].
    """
    entries: list[tuple[str, str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(',')
        station = parts[1].strip()
        colour = parts[2].strip()
        entries.append((station, colour))
    return entries


def expand_with_direction(
    entries: list[tuple[str, str]]
) -> list[tuple[str, str, int]]:
    """Expand each (station, colour) entry into two rows: direction=0 then direction=1.

    Preserves the input order so adjacent rows are inbound/outbound pairs.
    """
    expanded: list[tuple[str, str, int]] = []
    for station, colour in entries:
        expanded.append((station, colour, 0))
        expanded.append((station, colour, 1))
    return expanded


def main() -> None:
    """Read unique_stations.txt from project root, expand, write to api/data/."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)

    input_path = os.path.join(repo_root, 'unique_stations.txt')
    output_path = os.path.join(repo_root, 'api', 'data', 'unique_stations.txt')

    with open(input_path, 'r') as f:
        text = f.read()

    entries = parse_old_entries(text)
    expanded = expand_with_direction(entries)

    with open(output_path, 'w', newline='') as f:
        for idx, (station, colour, direction) in enumerate(expanded):
            f.write(f"{idx},{station},{colour},{direction}\n")

    print(
        f"Wrote {len(expanded)} rows to {output_path} "
        f"(from {len(entries)} input entries)",
        file=sys.stderr
    )


if __name__ == '__main__':
    main()
