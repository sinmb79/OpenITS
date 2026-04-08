# OpenITS Phase 0A Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Finish the remaining Phase 0A follow-up work by adding operator certificate scaffolding, planner-backed TOD persistence and deployment, EVP/protected-zone APIs, detector analytics, richer KPA binary frame helpers, and an expanded dashboard control surface.

**Architecture:** Keep the system locally runnable and mock-safe. The FastAPI server remains the source of truth for persistence, authorization, planning, and audit trails; the edge emulator expands to understand a binary KPA-like transport scaffold plus higher-level command actions; the dashboard layers operational controls and history views on top of the existing API and WebSocket snapshot feed.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Pydantic, Alembic, MQTT, Next.js 14, React, TypeScript, PostgreSQL/SQLite, pytest

---

### Task 1: Lock in new server behaviors with failing tests

**Files:**
- Modify: `apps/server/tests/test_api.py`
- Modify: `apps/server/tests/test_repository.py`
- Modify: `apps/server/tests/test_planning.py`
- Modify: `apps/server/tests/test_mqtt_bridge.py`
- Modify: `apps/edge-emulator/tests/test_kpa_protocol.py`
- Modify: `apps/edge-emulator/tests/test_runtime.py`

- [ ] **Step 1: Add failing API tests for certificate auth, TOD plan save/deploy, detector analytics, EVP submission, and protected-zone preview**
- [ ] **Step 2: Add failing repository tests for TOD plans, priority events, and detector analytics**
- [ ] **Step 3: Add failing edge tests for binary KPA frames and new command actions**
- [ ] **Step 4: Run targeted pytest commands and confirm each new behavior fails for the expected reason**

### Task 2: Implement persistence, planning, and auth scaffolding

**Files:**
- Modify: `apps/server/src/openits_server/api/models.py`
- Modify: `apps/server/src/openits_server/api/routes.py`
- Modify: `apps/server/src/openits_server/config.py`
- Modify: `apps/server/src/openits_server/auth.py`
- Modify: `apps/server/src/openits_server/db.py`
- Modify: `apps/server/src/openits_server/planning.py`
- Modify: `apps/server/src/openits_server/mqtt/bridge.py`
- Modify: `apps/server/src/openits_server/main.py`
- Modify: `apps/server/alembic/versions/20260408_0001_phase0a_core.py`

- [ ] **Step 1: Add persistent tables and query helpers for saved TOD plans, plan deployments, and EVP priority events**
- [ ] **Step 2: Replace the single dev command key check with a certificate-aware operator authorizer while preserving the local dev fallback**
- [ ] **Step 3: Add planner helpers for named plans, deployment commands, corridor grouping, and protected-zone previews**
- [ ] **Step 4: Expose new REST endpoints and keep audit logging consistent**

### Task 3: Expand edge emulator protocol coverage

**Files:**
- Modify: `apps/edge-emulator/src/openits_edge_emulator/kpa_protocol.py`
- Modify: `apps/edge-emulator/src/openits_edge_emulator/controller.py`
- Modify: `apps/edge-emulator/src/openits_edge_emulator/runtime.py`
- Modify: `docs/protocols/kpa-mock-contract.md`

- [ ] **Step 1: Implement a binary KPA-like frame format with checksum validation for scaffold mode**
- [ ] **Step 2: Teach the mock controller and runtime to handle TOD deployment and EVP actions**
- [ ] **Step 3: Document the protocol boundary clearly so later hardware integration knows what is still mock-only**

### Task 4: Expand the dashboard into an operator console

**Files:**
- Modify: `apps/dashboard/components/dashboard-shell.tsx`
- Modify: `apps/dashboard/lib/mock-intersections.ts`
- Modify: `apps/dashboard/app/globals.css`
- Modify: `apps/dashboard/.env.example`

- [ ] **Step 1: Add plan preview/save/deploy controls and EVP control inputs**
- [ ] **Step 2: Add detector analytics, command audit, and priority-event views**
- [ ] **Step 3: Keep the UI buildable without adding a separate dashboard test harness**

### Task 5: Refresh docs and verify the whole stack

**Files:**
- Modify: `README.md`
- Modify: `docs/handoffs/phase-0a-codex-handoff.md`
- Modify: `apps/server/.env.example`
- Modify: `docker-compose.yml`

- [ ] **Step 1: Document the new control/auth/planning flows in bilingual docs**
- [ ] **Step 2: Update env samples and compose defaults to match the new scaffolding**
- [ ] **Step 3: Run pytest, compile/build/typecheck, Alembic migration, and Docker verification before reporting completion**
