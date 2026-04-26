"""
Generate api/data/unique_stations.txt — expands each (station, colour) entry
with direction column, producing two LED indices per original entry.

Direction convention: see api/data/DIRECTION_CONVENTION.md
  direction=0 — inbound (toward Brisbane CBD)
  direction=1 — outbound (away from Brisbane CBD)

Adjacent rows are inbound/outbound pairs, preserving original ordering.
"""
import os
from typing import Optional


def parse_old_entries(text: str) -> list[tuple[str, str]]:
    """Parse original unique_stations.txt text into (station, colour) pairs.

    Strips whitespace from both station and colour fields.
    Skips blank lines. Ignores the index column.

    Args:
        text: Full file contents as a string.

    Returns:
        List of (station, colour) tuples in original file order.
    """
    entries: list[tuple[str, str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(',')
        if len(parts) < 3:
            continue
        station = parts[1].strip()
        colour = parts[2].strip()
        entries.append((station, colour))
    return entries


def expand_with_direction(
    entries: list[tuple[str, str]]
) -> list[tuple[str, str, int]]:
    """Expand each (station, colour) entry into two rows: dir=0 then dir=1.

    Preserves input ordering so adjacent rows are inbound/outbound pairs.

    Args:
        entries: List of (station, colour) tuples.

    Returns:
        List of (station, colour, direction) triples, length = 2 * len(entries).
    """
    expanded: list[tuple[str, str, int]] = []
    for station, colour in entries:
        expanded.append((station, colour, 0))
        expanded.append((station, colour, 1))
    return expanded


def main() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)
    source_path = os.path.join(repo_root, 'unique_stations.txt')
    output_path = os.path.join(repo_root, 'api', 'data', 'unique_stations.txt')

    with open(source_path) as f:
        text = f.read()

    entries = parse_old_entries(text)
    expanded = expand_with_direction(entries)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', newline='') as f:
        for idx, (station, colour, direction) in enumerate(expanded):
            f.write(f'{idx},{station},{colour},{direction}\n')

    print(f'Wrote {len(expanded)} rows to {output_path}')
    if len(expanded) > 208:
        print(
            f'NOTE: {len(expanded)} LED indices exceed 208-bit hardware budget. '
            'PCB layout must be reconciled in Phase 3.',
            flush=True
        )


if __name__ == '__main__':
    main()
