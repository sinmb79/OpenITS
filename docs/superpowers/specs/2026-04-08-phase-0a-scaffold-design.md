# OpenITS Phase 0A Scaffold Design

## Goal

Phase 0A creates a public, handoff-friendly scaffold for OpenITS. The output is a tool-light monorepo with a FastAPI server skeleton, a KPA mock edge emulator, a Next.js dashboard base, Docker orchestration, and handoff documentation.

## Approved Direction

- Monorepo layout: `apps/`, `packages/`, `infra/`, `docs/`
- Service split:
  - Dashboard uses HTTP/WebSocket-facing server endpoints
  - Edge emulator uses MQTT topics to simulate field behavior
  - PostgreSQL stores baseline status/history records
- Scope:
  - Include scaffolding, contracts, mocks, and local development wiring
  - Exclude full KPA 2010 implementation, Webster optimization, production auth, real hardware serial control, and SUMO integration

## Directory Layout

| Path | Responsibility |
| --- | --- |
| `apps/server` | FastAPI API, app config, MQTT bridge skeleton, data models |
| `apps/dashboard` | Next.js dashboard base with a Leaflet map and mock intersection cards |
| `apps/edge-emulator` | KPA mock controller and MQTT publishing skeleton |
| `packages/contracts` | Shared payload examples and contract notes for Phase 0A |
| `infra/docker` | Docker Compose support files for Mosquitto and PostgreSQL |
| `docs/` | Public project docs and Codex handoff material |

## Service Flow

```text
Dashboard (Next.js)
  -> FastAPI REST/WebSocket surface

FastAPI Server
  -> PostgreSQL for persisted records
  -> MQTT topics for edge command/status exchange

Edge Emulator
  -> Publishes status/detector snapshots
  -> Subscribes to command topics
```

## Deliverables

1. Monorepo scaffold and ignore rules
2. `docker-compose.yml` for `server`, `dashboard`, `mosquitto`, `postgres`, `edge-emulator`
3. FastAPI starter app with health and intersection routes
4. MQTT topic helper and bridge placeholder
5. Edge controller mock with deterministic state transitions
6. Next.js dashboard base with Leaflet-ready client map component
7. Public README and separate Phase 0A handoff/task document
