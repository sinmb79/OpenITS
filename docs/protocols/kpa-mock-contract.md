# KPA Mock Contract

## Korean

이 문서는 OpenITS Phase 0A에서 서버와 엣지 에뮬레이터가 공유하는 KPA 연동 스캐폴드 규약입니다. 실제 KPA 2010 제어기 바이트 프레임을 완성한 문서는 아니며, 로컬 테스트와 다음 하드웨어 통합 단계를 위한 중간 계약입니다.

### 핵심 경계

| 항목 | 현재 상태 |
| --- | --- |
| MQTT payload | JSON 기반, 사람 눈으로 추적 가능한 command/status 메시지 |
| KPA helper | `apps/edge-emulator/src/openits_edge_emulator/kpa_protocol.py` 에서 binary KPA-like frame 제공 |
| 실제 장비 대응 | 아직 미구현, 추후 controller vendor 사양서 필요 |

### 메시지 흐름

```text
Dashboard / Operator
  -> FastAPI control API
  -> MQTT command publish

Edge Emulator
  -> apply_command()
  -> build KPA-like binary frame
  -> publish status snapshot

Server
  -> consume MQTT status
  -> persist DB snapshot/history
  -> expose REST/WebSocket view
```

### MQTT Topic

| Topic | Publisher | Consumer | 의미 |
| --- | --- | --- | --- |
| `openits/{city}/{intersection}/command` | Server | Edge emulator | force phase, TOD deploy, EVP preempt |
| `openits/{city}/{intersection}/status` | Edge emulator | Server | 현재 phase, mode, detector 상태, last frame hex |
| `openits/{city}/+/status` | N/A | Server | wildcard subscription |

### JSON Command Payload 예시

```json
{
  "action": "apply_tod_plan",
  "plan_id": "TOD-001",
  "intersection_id": "ICN-0042",
  "issuer_id": "planner-1",
  "phase": "TOD_PLAN"
}
```

```json
{
  "action": "evp_preempt",
  "vehicle_id": "EV-119",
  "phase": "NS_THROUGH",
  "route_id": "fire-west",
  "priority_strategy": "preempt",
  "issuer_id": "dispatch-1"
}
```

### Binary KPA-like Frame Layout

```text
STX(0x7E) | VERSION(0x01) | TYPE(1B) | LENGTH(1B) | PAYLOAD(nB) | CRC16(2B) | ETX(0x7F)
```

| Type | Meaning | Payload |
| --- | --- | --- |
| `0x10` | force phase | `phase` |
| `0x11` | TOD deploy | `plan_id|phase` |
| `0x12` | EVP preempt | `vehicle_id|phase` |
| `0x20` | status | `intersection_id|current_phase|detector_count` |

### 주의 사항

1. 이 binary frame은 실제 제어기 vendor frame이 아니라 테스트용 scaffold입니다.
2. checksum은 현재 `CRC16-CCITT` 로 계산합니다.
3. serial transport, polling cycle, ACK/NAK, interlock 규칙은 아직 비어 있습니다.

## English

This document defines the shared OpenITS Phase 0A protocol scaffold between the server and the edge emulator. It is not the final KPA 2010 hardware protocol. Instead, it keeps the stack locally testable while preparing a clean handoff to the real controller-integration phase.

### Current boundary

| Item | Current state |
| --- | --- |
| MQTT payloads | JSON command/status messages for control-plane readability |
| KPA helper | Binary KPA-like frame helper in `apps/edge-emulator/src/openits_edge_emulator/kpa_protocol.py` |
| Real controller support | Not implemented yet; vendor-specific frame tables are still required |

### Binary frame layout

```text
STX | VERSION | TYPE | LENGTH | PAYLOAD | CRC16 | ETX
```

### Remaining real-hardware work

1. Replace the KPA-like frame helper with actual vendor frame definitions.
2. Add serial transport parameters, polling cadence, and ACK handling.
3. Map controller interlocks and safety states into the server/edge contract.
