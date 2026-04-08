# OpenITS Phase 0A Codex Handoff

## Korean

이 문서는 다음 Codex 세션이 바로 이어서 작업할 수 있도록 현재 상태와 남은 고도화 지점을 정리한 핸드오프입니다. 현재 저장소는 단순 골격 수준을 넘어, 제어 API, 계획 저장/배포, EVP 흐름, detector 분석, KPA-like binary frame helper, 운영 대시보드까지 한 번에 검증 가능한 상태입니다.

### 현재 구현 완료 범위

| 영역 | 파일 | 상태 |
| --- | --- | --- |
| Server API | `apps/server/src/openits_server/api/*` | 교차로 조회, command, detector history, detector analytics, audit, TOD preview/save/deploy, EVP, protected-zone preview |
| Persistence | `apps/server/src/openits_server/db.py` | intersections, detector_events, command_audit, tod_plans, priority_events |
| Auth scaffold | `apps/server/src/openits_server/auth.py` | dev key + certificate fingerprint 기반 제어 접근 검증 |
| Planner | `apps/server/src/openits_server/planning.py` | Webster cycle, TOD segmentation, deploy command builder, EVP command builder, protected-zone preview |
| Edge | `apps/edge-emulator/src/openits_edge_emulator/*` | force phase, TOD apply, EVP preempt, KPA-like binary frame codec |
| Dashboard | `apps/dashboard/components/dashboard-shell.tsx` | 지도, 실시간 상태, 제어 버튼, TOD save/deploy, EVP, 이력/분석 패널 |
| Migration | `apps/server/alembic/versions/20260408_0001_phase0a_core.py` | 초기 테이블 + TOD/priority 확장 포함 |

### 검증 기준

| 검증 | 명령 |
| --- | --- |
| Python tests | `python -m pytest apps/server/tests apps/edge-emulator/tests -q` |
| Python compile | `python -m compileall apps/server/src apps/edge-emulator/src` |
| Dashboard build | `npx next build` |
| TypeScript | `npx tsc --noEmit` |
| Alembic | `python -m alembic -c apps/server/alembic.ini upgrade head` |
| Docker | `docker compose up -d --build` |

### 다음 세션에서 바로 보면 좋은 파일

1. `apps/server/src/openits_server/api/routes.py`
2. `apps/server/src/openits_server/db.py`
3. `apps/server/src/openits_server/planning.py`
4. `apps/edge-emulator/src/openits_edge_emulator/kpa_protocol.py`
5. `apps/dashboard/components/dashboard-shell.tsx`

### 아직 남은 진짜 제품화 작업

1. ingress 또는 gateway 단의 실 mTLS / cert 검증으로 scaffold auth 대체
2. 장비 사양서 기반 실제 KPA 바이트 프레임과 serial timing 반영
3. corridor-level optimizer, 스케줄 배포, rollback 정책 추가
4. EVP recovery 정책과 protected-zone 제어 로직 세분화
5. 운영용 관제 권한 모델, 감사 정책, 장기 retention 정책 정리

## English

This handoff captures the current Phase 0A state so a future Codex session can continue immediately. The repo now goes beyond a bare scaffold: it includes control APIs, persisted TOD planning and deployment, EVP flows, detector analytics, a KPA-like binary frame helper, and an operator dashboard that exercises those capabilities.

### Implemented now

| Area | Notes |
| --- | --- |
| Server | Intersections, commands, detector history, detector analytics, audit, TOD preview/save/deploy, EVP request flow, protected-zone preview |
| Persistence | SQLAlchemy tables for intersections, detector events, command audit, TOD plans, and priority events |
| Auth | Dev command key fallback plus certificate fingerprint scaffold |
| Edge emulator | Force phase, TOD apply, EVP preempt, binary KPA-like frame encoding/decoding |
| Dashboard | Live map, control console, TOD plan management, EVP requests, audit and analytics panels |

### Productization backlog

| Priority | Next step |
| --- | --- |
| 1 | Replace scaffold auth with ingress-backed real certificate validation |
| 2 | Implement actual controller-specific KPA serial frames and timings |
| 3 | Add corridor optimizer and scheduled deployment workflow |
| 4 | Harden EVP recovery, protected zones, and operator policy rules |
