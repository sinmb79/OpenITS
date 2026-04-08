from openits_edge_emulator.kpa_protocol import (
    decode_command_frame,
    decode_status_frame,
    encode_evp_preempt_command,
    encode_force_phase_command,
    encode_status_frame,
    encode_tod_plan_command,
)


def test_encode_force_phase_command_builds_binary_frame() -> None:
    frame = encode_force_phase_command("EW_LEFT")

    decoded = decode_command_frame(frame)
    assert decoded["action"] == "force_phase"
    assert decoded["phase"] == "EW_LEFT"


def test_encode_tod_plan_command_builds_plan_deploy_frame() -> None:
    frame = encode_tod_plan_command("TOD-001", "FLASH")

    decoded = decode_command_frame(frame)
    assert decoded["action"] == "apply_tod_plan"
    assert decoded["plan_id"] == "TOD-001"
    assert decoded["phase"] == "FLASH"


def test_encode_evp_preempt_command_builds_priority_frame() -> None:
    frame = encode_evp_preempt_command("EV-119", "NS_THROUGH")

    decoded = decode_command_frame(frame)
    assert decoded["action"] == "evp_preempt"
    assert decoded["vehicle_id"] == "EV-119"
    assert decoded["phase"] == "NS_THROUGH"


def test_decode_status_frame_extracts_phase_and_detector_count() -> None:
    frame = encode_status_frame("ICN-0042", "NS_THROUGH", 2)
    decoded = decode_status_frame(frame)

    assert decoded["intersection_id"] == "ICN-0042"
    assert decoded["current_phase"] == "NS_THROUGH"
    assert decoded["detector_count"] == 2


def test_decode_status_frame_rejects_corrupted_checksum() -> None:
    frame = bytearray(encode_status_frame("ICN-0042", "NS_THROUGH", 2))
    frame[-3] ^= 0xFF

    try:
        decode_status_frame(bytes(frame))
    except ValueError as exc:
        assert "checksum" in str(exc).lower()
    else:
        raise AssertionError("Expected corrupted frame to raise ValueError")
