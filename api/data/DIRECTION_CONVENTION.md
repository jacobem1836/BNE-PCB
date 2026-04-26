# Direction Convention — Phase 1

The route_short_name in train_routes.txt is a 4-char code: SOURCE (chars 0-1) + DEST (chars 2-3).
Examples: BRVL = Brisbane→Varsity Lakes, VLBR = Varsity Lakes→Brisbane.

## Direction values

- **direction = 1** — train is heading AWAY FROM Brisbane CBD (origin is Brisbane: prefix starts with `BR`)
- **direction = 0** — train is heading TOWARD Brisbane CBD (origin is NOT Brisbane: prefix does NOT start with `BR`)

## Cross-network and loop routes

For routes where neither endpoint is Brisbane (e.g. IPNA = Ipswich→Nambour) and loop routes (e.g. BNBN, BRBR):
- Use the lexicographic order of the 4-char prefix as the tiebreaker.
- The prefix that is lexicographically smaller across the (forward, reverse) pair gets direction = 0.
- Loop routes (same source and dest) get direction = 0.

## Files using this convention

- `api/data/lines4.txt` — direction column for each 4-char prefix
- `api/data/unique_stations.txt` — direction column for each LED index

Both files MUST agree: a route with direction=1 in lines4.txt lights LEDs whose direction column is 1 in unique_stations.txt.
