from __future__ import annotations

STX = 0x7E
ETX = 0x7F
VERSION = 0x01

FRAME_FORCE_PHASE = 0x10
FRAME_TOD_DEPLOY = 0x11
FRAME_EVP_PREEMPT = 0x12
FRAME_STATUS = 0x20


def _crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def _pack_frame(frame_type: int, payload: bytes) -> bytes:
    header = bytes([STX, VERSION, frame_type, len(payload)])
    checksum = _crc16_ccitt(header[1:] + payload).to_bytes(2, "big")
    return header + payload + checksum + bytes([ETX])


def _unpack_frame(frame: bytes) -> tuple[int, bytes]:
    if len(frame) < 7:
        raise ValueError("Frame too short")
    if frame[0] != STX or frame[-1] != ETX:
        raise ValueError("Invalid frame boundary")
    version = frame[1]
    if version != VERSION:
        raise ValueError("Unsupported protocol version")

    frame_type = frame[2]
    payload_length = frame[3]
    payload = frame[4 : 4 + payload_length]
    checksum_bytes = frame[4 + payload_length : 6 + payload_length]
    if len(payload) != payload_length or len(checksum_bytes) != 2:
        raise ValueError("Malformed frame length")

    expected_checksum = int.from_bytes(checksum_bytes, "big")
    actual_checksum = _crc16_ccitt(frame[1 : 4 + payload_length])
    if expected_checksum != actual_checksum:
        raise ValueError("Invalid checksum")

    return frame_type, payload


def encode_force_phase_command(phase: str) -> bytes:
    return _pack_frame(FRAME_FORCE_PHASE, phase.encode("utf-8"))


def encode_tod_plan_command(plan_id: str, phase: str) -> bytes:
    return _pack_frame(FRAME_TOD_DEPLOY, f"{plan_id}|{phase}".encode("utf-8"))


def encode_evp_preempt_command(vehicle_id: str, phase: str) -> bytes:
    return _pack_frame(FRAME_EVP_PREEMPT, f"{vehicle_id}|{phase}".encode("utf-8"))


def encode_status_frame(intersection_id: str, current_phase: str, detector_count: int) -> bytes:
    payload = f"{intersection_id}|{current_phase}|{detector_count}".encode("utf-8")
    return _pack_frame(FRAME_STATUS, payload)


def decode_command_frame(frame: bytes) -> dict[str, str]:
    frame_type, payload = _unpack_frame(frame)
    decoded = payload.decode("utf-8")
    if frame_type == FRAME_FORCE_PHASE:
        return {"action": "force_phase", "phase": decoded}
    if frame_type == FRAME_TOD_DEPLOY:
        plan_id, phase = decoded.split("|", maxsplit=1)
        return {"action": "apply_tod_plan", "plan_id": plan_id, "phase": phase}
    if frame_type == FRAME_EVP_PREEMPT:
        vehicle_id, phase = decoded.split("|", maxsplit=1)
        return {"action": "evp_preempt", "vehicle_id": vehicle_id, "phase": phase}
    raise ValueError("Unsupported command frame type")


def decode_status_frame(frame: bytes) -> dict[str, object]:
    frame_type, payload = _unpack_frame(frame)
    if frame_type != FRAME_STATUS:
        raise ValueError("Expected STATUS frame")

    intersection_id, current_phase, detector_count = payload.decode("utf-8").split("|", maxsplit=2)
    return {
        "intersection_id": intersection_id,
        "current_phase": current_phase,
        "detector_count": int(detector_count),
    }
