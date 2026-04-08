# OpenITS

예산 제약이 큰 도시에서도 바로 실험을 시작할 수 있는 오픈형 교통신호 운영 스캐폴드입니다. [English README](./README.en.md)

## 개요

OpenITS는 관제 서버, MQTT 메시지 버스, KPA 기반 엣지 에뮬레이터, 운영 대시보드를 하나의 모노레포로 묶어 교통신호 운영 소프트웨어를 빠르게 검증할 수 있게 만든 공개용 프로젝트입니다.

```mermaid
flowchart LR
  Dashboard["Dashboard<br/>Next.js + Leaflet"] --> API["FastAPI API / WebSocket"]
  API --> DB["PostgreSQL / SQLite"]
  API --> MQTT["Mosquitto MQTT"]
  MQTT --> Edge["Edge Emulator<br/>KPA Mock Controller"]
  API --> Planner["TOD / EVP Planner"]
  Planner --> API
```

## 현재 포함 범위

| 영역 | 내용 |
| --- | --- |
| 관제 서버 | 교차로 목록, WebSocket 스냅샷, 제어 명령 API, detector 이력/분석, audit, TOD 저장/배포, EVP 요청, protected-zone preview |
| 엣지 에뮬레이터 | force phase, TOD plan 적용, EVP preempt, KPA-like binary frame helper, MQTT 상태 발행 |
| 대시보드 | 지도, 실시간 교차로 상태, 강제현시 제어, TOD plan 저장/배포, EVP 요청, 분석/이력 패널 |
| 영속화 | SQLAlchemy 런타임, Alembic 초기 마이그레이션, SQLite/PostgreSQL 공용 스캐폴드 |
| 인증 스캐폴드 | dev command key + operator certificate fingerprint 기반 제어 인증 틀 |

## 디렉토리 구조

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

## 빠른 시작

```bash
docker compose up -d --build
```

```bash
python -m pytest apps/server/tests apps/edge-emulator/tests -q
```

```bash
cd apps/dashboard
npx next build
npx tsc --noEmit
```

## 기본 접속 주소

| 서비스 | 주소 |
| --- | --- |
| Dashboard | `http://localhost:3000` |
| Server API | `http://localhost:8010` |
| Health | `http://localhost:8010/health` |
| MQTT Broker | `localhost:1883` |

## 운영 흐름

```text
대시보드 명령
  -> FastAPI 인증/감사
  -> MQTT command publish
  -> Edge Emulator 적용
  -> status publish
  -> Server DB 반영
  -> Dashboard WebSocket 갱신
```

## 공개 문서

| 문서 | 용도 |
| --- | --- |
| [`README.en.md`](./README.en.md) | 영문 설명서 |
| [`docs/handoffs/phase-0a-codex-handoff.md`](./docs/handoffs/phase-0a-codex-handoff.md) | 다음 Codex 세션 인수인계 |
| [`docs/protocols/kpa-mock-contract.md`](./docs/protocols/kpa-mock-contract.md) | KPA mock / binary scaffold 규약 |
| [`docs/superpowers/plans/2026-04-08-phase-0a-completion.md`](./docs/superpowers/plans/2026-04-08-phase-0a-completion.md) | 구현 완료 계획서 |

## 다음 제품화 백로그

1. ingress 또는 gateway 단의 실 mTLS / cert 검증으로 scaffold auth 대체
2. 장비 사양서 기반 실제 KPA serial frame과 timing 반영
3. corridor-level optimizer, 스케줄 배포, rollback 정책 추가
4. EVP recovery 정책과 protected-zone 제어 로직 세분화
