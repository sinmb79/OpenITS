# OpenITS

Open-source traffic signal operations scaffold for cities that need a practical starting point before a full ITS rollout. [한국어 README](./README.md)

## Overview

OpenITS packages a control server, MQTT message bus, KPA-oriented edge emulator, and operator dashboard into a single monorepo so traffic-signal software can be prototyped and validated quickly.

```mermaid
flowchart LR
  Dashboard["Dashboard<br/>Next.js + Leaflet"] --> API["FastAPI API / WebSocket"]
  API --> DB["PostgreSQL / SQLite"]
  API --> MQTT["Mosquitto MQTT"]
  MQTT --> Edge["Edge Emulator<br/>KPA Mock Controller"]
  API --> Planner["TOD / EVP Planner"]
  Planner --> API
```

## What is included

| Area | Details |
| --- | --- |
| Control server | Intersection list, WebSocket snapshots, control command API, detector history/analytics, audit, TOD save/deploy, EVP request flow, protected-zone preview |
| Edge emulator | Force-phase handling, TOD plan application, EVP preempt flow, KPA-like binary frame helper, MQTT status publishing |
| Dashboard | Map, live intersection cards, force-phase controls, TOD plan save/deploy UI, EVP request UI, analytics/history panels |
| Persistence | SQLAlchemy runtime plus Alembic bootstrap for SQLite/PostgreSQL |
| Auth scaffold | Dev command key fallback plus operator certificate fingerprint scaffold |

## Repository layout

```text
apps/
  server          FastAPI API, planning, auth, persistence, MQTT bridge
  dashboard       Next.js operator console + Leaflet map
  edge-emulator   Mock controller, MQTT runtime, KPA-like frame codec
packages/
  contracts       Example payloads and shared contract notes
infra/
  docker          Mosquitto and PostgreSQL bootstrap files
docs/
  handoffs        Codex handoff notes
  protocols       Mock protocol notes
  superpowers     design and implementation plans
```

## Quick start

```bash
docker compose up -d --build
python -m pytest apps/server/tests apps/edge-emulator/tests -q
cd apps/dashboard
npx next build
npx tsc --noEmit
```

## Default local endpoints

| Service | Address |
| --- | --- |
| Dashboard | `http://localhost:3000` |
| Server API | `http://localhost:8010` |
| Health | `http://localhost:8010/health` |
| MQTT Broker | `localhost:1883` |

## Runtime flow

```text
Dashboard command
  -> FastAPI auth/audit
  -> MQTT command publish
  -> Edge Emulator apply
  -> status publish
  -> Server DB persistence
  -> Dashboard WebSocket refresh
```

## Public docs

| Document | Purpose |
| --- | --- |
| [`README.md`](./README.md) | Korean primary README |
| [`docs/handoffs/phase-0a-codex-handoff.md`](./docs/handoffs/phase-0a-codex-handoff.md) | Codex continuation handoff |
| [`docs/protocols/kpa-mock-contract.md`](./docs/protocols/kpa-mock-contract.md) | KPA mock / binary scaffold contract |
| [`docs/superpowers/plans/2026-04-08-phase-0a-completion.md`](./docs/superpowers/plans/2026-04-08-phase-0a-completion.md) | Completed implementation plan |

## Productization backlog

1. Replace scaffold auth with ingress-backed real mTLS or certificate verification.
2. Swap the KPA-like helper for actual controller-specific serial frames and timings.
3. Add corridor-level optimization, scheduled deployments, and rollback policy.
4. Expand EVP recovery policy and protected-zone control logic.
