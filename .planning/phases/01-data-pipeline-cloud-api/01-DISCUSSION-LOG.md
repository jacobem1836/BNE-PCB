# Phase 1: Data Pipeline + Cloud API - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-25
**Phase:** 01-data-pipeline-cloud-api
**Areas discussed:** Direction detection, Train at station definition, Cloud hosting, API tech stack

---

## Direction Detection

| Option | Description | Selected |
|--------|-------------|----------|
| Direction column in unique_stations.txt | Rebuild mapping table with direction column; index encodes direction | ✓ |
| Platform number inference | Infer from platform_code in station_ids.txt | |
| trips.txt cross-reference | Cross-reference direction_id per DATA-05 spec | |
| Defer to Phase 3 | Add direction when PCB layout finalised | |

**User's choice:** Direction is implicit in the route_id prefix — each route is already directional. No trips.txt cross-reference needed. unique_stations.txt rebuilt with direction column.

**Notes:** User clarified that each route prefix corresponds to a single direction (e.g. Brisbane→Airport is always one prefix, Airport→Brisbane is always another). This makes direction derivable from the existing route_id without any additional data source.

---

## "Train at Station" Definition

| Option | Description | Selected |
|--------|-------------|----------|
| stop_id present (any status) | Light LED whenever stop_id maps to known station | ✓ |
| STOPPED_AT only | Only light when current_status == STOPPED_AT | |
| STOPPED_AT + IN_TRANSIT_TO | Light for any non-INCOMING_AT status | |

**User's choice:** Option A — stop_id present, regardless of current_status. Preserves existing behaviour.

---

## Cloud Hosting Platform

| Option | Description | Selected |
|--------|-------------|----------|
| Railway | $5/mo hobby tier, good Python support | |
| Render | Free tier sleeps after 15 min inactivity | |
| Fly.io | Free tier always-on VMs, more DevOps overhead | ✓ |
| You decide | No preference | |

**User's choice:** Fly.io — free tier, always-on. User noted Railway costs money.

---

## API Tech Stack

| Option | Description | Selected |
|--------|-------------|----------|
| Flask | Minimal, single endpoint, gunicorn deployment | ✓ |
| FastAPI | Async, auto-docs, overkill for one endpoint | |
| Raw http.server | Zero deps, ugly, hard to deploy | |

**User's choice:** Deferred to Claude — Flask selected as simplest fit.

---

## Deferred Ideas

- Solid vs blink LED states (STOPPED_AT vs IN_TRANSIT_TO) — noted for v2
