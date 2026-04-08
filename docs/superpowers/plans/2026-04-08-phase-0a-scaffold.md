# OpenITS Phase 0A Scaffold Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the OpenITS Phase 0A monorepo scaffold for Codex handoff with a runnable project skeleton and documented next steps.

**Architecture:** Use a tool-light monorepo with three apps: FastAPI server, Next.js dashboard, and Python edge emulator. Keep behavior thin and testable, use MQTT topic contracts for field simulation, and leave advanced traffic logic for later phases.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Pydantic, Next.js 14, React, Leaflet, Mosquitto, PostgreSQL, Docker Compose, pytest

---

### Task 1: Write the red tests for server/topic behavior

**Files:**
- Create: `apps/server/tests/test_topics.py`
- Create: `apps/server/tests/test_api.py`
- Test: `apps/server/tests/test_topics.py`
- Test: `apps/server/tests/test_api.py`

- [ ] **Step 1: Write the failing tests**
- [ ] **Step 2: Run `pytest apps/server/tests -q` and confirm import failures**
- [ ] **Step 3: Implement the minimal server/topic code**
- [ ] **Step 4: Re-run `pytest apps/server/tests -q` until green**

### Task 2: Write the red tests for edge emulator behavior

**Files:**
- Create: `apps/edge-emulator/tests/test_controller.py`
- Test: `apps/edge-emulator/tests/test_controller.py`

- [ ] **Step 1: Write the failing tests**
- [ ] **Step 2: Run `pytest apps/edge-emulator/tests -q` and confirm import failures**
- [ ] **Step 3: Implement the minimal edge emulator controller**
- [ ] **Step 4: Re-run `pytest apps/edge-emulator/tests -q` until green**

### Task 3: Scaffold infrastructure and app shells

**Files:**
- Create: `docker-compose.yml`
- Create: `infra/docker/mosquitto/mosquitto.conf`
- Create: `infra/docker/postgres/init/001-bootstrap.sql`
- Create: `apps/server/Dockerfile`
- Create: `apps/dashboard/Dockerfile`
- Create: `apps/edge-emulator/Dockerfile`
- Create: app-level `pyproject.toml` / `package.json` files

- [ ] **Step 1: Add container definitions with named services**
- [ ] **Step 2: Wire ports, environment variables, and bind mounts**
- [ ] **Step 3: Add starter dependency manifests and Dockerfiles**

### Task 4: Build dashboard and documentation skeleton

**Files:**
- Create: `apps/dashboard/app/layout.tsx`
- Create: `apps/dashboard/app/page.tsx`
- Create: `apps/dashboard/components/intersection-map.tsx`
- Create: `apps/dashboard/lib/mock-intersections.ts`
- Create: `README.md`
- Create: `docs/handoffs/phase-0a-codex-handoff.md`

- [ ] **Step 1: Add Next.js base files and Leaflet-ready client map**
- [ ] **Step 2: Add README with repo overview and quick start**
- [ ] **Step 3: Add a Phase 0A handoff task list for the next Codex pass**

### Task 5: Verify the scaffold

**Files:**
- Verify: `apps/server/tests/test_topics.py`
- Verify: `apps/server/tests/test_api.py`
- Verify: `apps/edge-emulator/tests/test_controller.py`

- [ ] **Step 1: Run targeted pytest commands**
- [ ] **Step 2: Run `python -m compileall apps/server/src apps/edge-emulator/src`**
- [ ] **Step 3: Report verification results with exact commands**
