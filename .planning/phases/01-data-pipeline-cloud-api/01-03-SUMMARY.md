---
phase: 01-data-pipeline-cloud-api
plan: 03
subsystem: deploy
status: partial — blocked at human-action checkpoint (Task 3)
tags: [python, flask, docker, fly.io, gunicorn, deployment]

requires:
  - "api/pipeline.py (from Plan 02)"
  - "api/data/* (from Plan 01)"

provides:
  - "api/app.py — Flask app with /leds and /health endpoints"
  - "api/test_app.py — 7 Flask test_client tests"
  - "api/requirements.txt — 5 pinned dependencies"
  - "Dockerfile — python:3.11-slim, gunicorn --workers=1 --threads=2"
  - ".dockerignore — excludes build-irrelevant files"
  - "fly.toml — always-on Fly.io config, syd region"

affects:
  - phase-02-esp32-firmware (needs deployed URL)

tech-stack:
  added:
    - flask==3.1.3
    - gunicorn==25.3.0
  patterns:
    - "PIPELINE_NO_POLL=1 env var guards background thread during tests"
    - "gunicorn --workers=1 --threads=2 keeps polling-thread state in one process"
    - "fly.toml auto_stop_machines=off for always-on machine"

key-files:
  created:
    - api/app.py
    - api/test_app.py
    - api/requirements.txt
    - Dockerfile
    - .dockerignore
    - fly.toml
  modified: []

key-decisions:
  - "PIPELINE_NO_POLL=1 env guard chosen over mock-at-import to keep app.py clean"
  - "gunicorn single worker with 2 threads per RESEARCH.md Pitfall 2 (polling thread state)"
  - "fly.toml app name = bne-pcb-api (user may change if name taken)"

duration: partial (Tasks 1-2 complete, Tasks 3-4 pending human action)
completed: 2026-04-26 (partial)
---

# Phase 01 Plan 03: Cloud API Deployment Summary (PARTIAL)

**Flask app + Docker container built and verified locally — blocked at Fly.io auth checkpoint awaiting user action**

## Status

**Tasks 1-2 complete. Tasks 3-4 require human action (Fly.io authentication and deployment).**

## Performance

- **Started:** 2026-04-26
- **Tasks completed:** 2 of 4
- **Files created:** 6

## Accomplishments

### Task 1: Flask app, tests, requirements.txt (COMPLETE)

- Built `api/app.py` with `/leds` (26-byte bitmask, `application/octet-stream`, `Cache-Control: no-store`) and `/health` (JSON) endpoints
- Implemented `PIPELINE_NO_POLL=1` env-var guard to prevent background polling during tests
- Created `api/requirements.txt` with exactly 5 pinned dependencies
- All 7 Flask `test_client` tests pass (including polling guard test)

### Task 2: Dockerfile, .dockerignore, fly.toml (COMPLETE)

- Dockerfile uses `python:3.11-slim`, runs gunicorn with `--workers=1 --threads=2` on port 8080
- Health check embedded: `urllib.request.urlopen('http://127.0.0.1:8080/health')`
- `.dockerignore` excludes `.planning`, `.git`, `scripts`, `filtering`, root-level CSVs
- `fly.toml` configured for `syd` region, `auto_stop_machines = "off"`, `auto_start_machines = false`
- `docker build` succeeded; local container verified:
  - `GET /leds` → HTTP 200, `Content-Type: application/octet-stream`, exactly 26 bytes
  - `GET /health` → `{"bitmask_bytes": 26, "led_count": 408, "ok": true}`

## Task Commits

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 (RED) | Flask app tests | b9c2b68 | api/test_app.py |
| 1 (GREEN) | Flask app + requirements | 5f2f6bd | api/app.py, api/requirements.txt |
| 2 | Docker + fly.toml | 915c5b6 | Dockerfile, .dockerignore, fly.toml |

## Blocked: Task 3 — Human Action Required

**Task 3 (checkpoint:human-action):** User must authenticate with Fly.io and validate fly.toml before Task 4 (deployment) can run.

See checkpoint details below.

## Tasks Remaining

### Task 3: Fly.io auth (BLOCKED — human action)

Steps:
1. `brew install flyctl` (if not installed)
2. `fly auth login` (opens browser)
3. `fly auth whoami` — confirm email printed
4. Add payment method at https://fly.io/dashboard/<org>/billing
5. (Optional) Edit `fly.toml` line 1 if `bne-pcb-api` is taken: `app = "your-unique-name"`
6. `fly config validate` — must print "Valid"
7. Reply "approved" to resume

### Task 4: Deploy to Fly.io (BLOCKED — requires Task 3)

Commands to run after user approves:
```
APP_NAME=$(grep '^app =' fly.toml | head -1 | sed 's/app = "//; s/"//')
fly apps create "$APP_NAME" || echo "App may already exist — continuing"
fly deploy --remote-only
```

Then verify:
```
URL="https://${APP_NAME}.fly.dev"
curl -s -o /tmp/public_leds.bin -w 'HTTP %{http_code} | type=%{content_type} | size=%{size_download}\n' "${URL}/leds"
curl -s "${URL}/health"
```

## Deviations from Plan

None — Tasks 1 and 2 executed exactly as planned.

## Known Stubs

None — all implemented functionality is fully wired. The deployment URL is not yet available (pending Task 3-4).

## Threat Flags

None — no new security surface beyond what the plan's threat register covers:
- T-03-03 (TLS): `force_https = true` confirmed in fly.toml
- T-03-05 (supply chain): all deps pinned in requirements.txt, `python:3.11-slim` (not :latest)
- T-03-06 (logging): `--access-logfile=-` in gunicorn CMD

## Self-Check

- `api/app.py` exists: FOUND
- `api/test_app.py` exists: FOUND
- `api/requirements.txt` exists: FOUND
- `Dockerfile` exists: FOUND
- `.dockerignore` exists: FOUND
- `fly.toml` exists: FOUND
- Commits b9c2b68, 5f2f6bd, 915c5b6: FOUND
- 7/7 Flask tests pass: VERIFIED
- Local container /leds → 26 bytes HTTP 200: VERIFIED

## Self-Check: PASSED (Tasks 1-2)

---
*Phase: 01-data-pipeline-cloud-api*
*Status: Partial — blocked at human-action checkpoint*
*Updated: 2026-04-26*
