# OpenITS Phase 0A Remaining Work Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the Phase 0A scaffold with operator command publishing, detector history persistence, KPA mock frame helpers, auth/audit scaffolding, and baseline Webster/TOD planning.

**Architecture:** Keep all additions in scaffold mode: server owns persistence, command authorization, audit recording, and planning helpers; the edge emulator owns mock KPA encoding/decoding plus command application; the dashboard becomes a thin control surface over the existing API/WebSocket flows. New behavior must remain locally testable with SQLite and mock MQTT semantics.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Pydantic, Next.js 14, React, TypeScript, MQTT, PostgreSQL/SQLite, pytest

---

### Task 1: Add command API and dashboard control surface

**Files:**
- Modify: `apps/server/src/openits_server/api/models.py`
- Modify: `apps/server/src/openits_server/api/routes.py`
- Modify: `apps/server/src/openits_server/mqtt/bridge.py`
- Modify: `apps/dashboard/components/dashboard-shell.tsx`
- Test: `apps/server/tests/test_api.py`

- [ ] **Step 1: Write failing server tests for command submission**
- [ ] **Step 2: Run targeted pytest command and confirm failure**
- [ ] **Step 3: Implement minimal command endpoint and bridge publish helper**
- [ ] **Step 4: Add dashboard command controls against the new endpoint**
- [ ] **Step 5: Re-run server tests and dashboard build**

### Task 2: Persist detector history and audit entries

**Files:**
- Modify: `apps/server/src/openits_server/db.py`
- Modify: `apps/server/src/openits_server/api/models.py`
- Modify: `apps/server/src/openits_server/api/routes.py`
- Test: `apps/server/tests/test_repository.py`
- Test: `apps/server/tests/test_mqtt_bridge.py`

- [ ] **Step 1: Write failing repository tests for detector events and audit logs**
- [ ] **Step 2: Run targeted pytest command and confirm failure**
- [ ] **Step 3: Implement minimal tables and query helpers**
- [ ] **Step 4: Expose read endpoints for history/audit**
- [ ] **Step 5: Re-run affected tests**

### Task 3: Add mock KPA frame helpers

**Files:**
- Create: `apps/edge-emulator/src/openits_edge_emulator/kpa_protocol.py`
- Test: `apps/edge-emulator/tests/test_kpa_protocol.py`
- Modify: `docs/protocols/kpa-mock-contract.md`

- [ ] **Step 1: Write failing tests for encode/decode helpers**
- [ ] **Step 2: Run targeted pytest command and confirm failure**
- [ ] **Step 3: Implement minimal frame encoder/decoder for scaffold mode**
- [ ] **Step 4: Document that these are mock frames, not real KPA 2010 bytes**
- [ ] **Step 5: Re-run edge tests**

### Task 4: Add auth/audit scaffolding and baseline planner

**Files:**
- Create: `apps/server/src/openits_server/auth.py`
- Create: `apps/server/src/openits_server/planning.py`
- Modify: `apps/server/src/openits_server/api/routes.py`
- Test: `apps/server/tests/test_api.py`
- Test: `apps/server/tests/test_planning.py`

- [ ] **Step 1: Write failing tests for command auth and planner outputs**
- [ ] **Step 2: Run targeted pytest command and confirm failure**
- [ ] **Step 3: Implement minimal authorizer and Webster/TOD helpers**
- [ ] **Step 4: Expose planner preview endpoint**
- [ ] **Step 5: Re-run affected tests**

### Task 5: Re-verify the full stack

**Files:**
- Verify: `apps/server/tests/*`
- Verify: `apps/edge-emulator/tests/*`
- Verify: `apps/dashboard/*`
- Verify: `docker-compose.yml`

- [ ] **Step 1: Run full pytest suite**
- [ ] **Step 2: Run compile/build/type-check commands**
- [ ] **Step 3: Restart Docker Compose and verify live endpoints**
