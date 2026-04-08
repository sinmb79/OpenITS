import json

from openits_edge_emulator.runtime import EdgeEmulatorRuntime


def test_runtime_builds_status_payload_from_controller_snapshot() -> None:
    runtime = EdgeEmulatorRuntime(city_id="seoul-demo", intersection_id="ICN-0042")

    topic, payload = runtime.build_status_message()

    decoded = json.loads(payload.decode("utf-8"))
    assert topic == "openits/seoul-demo/ICN-0042/status"
    assert decoded["intersection_id"] == "ICN-0042"
    assert decoded["current_phase"] == "NS_THROUGH"


def test_runtime_applies_command_payload_and_updates_phase() -> None:
    runtime = EdgeEmulatorRuntime(city_id="seoul-demo", intersection_id="ICN-0042")

    runtime.handle_command_payload(json.dumps({"action": "force_phase", "phase": "EW_LEFT"}).encode("utf-8"))

    _, payload = runtime.build_status_message()
    decoded = json.loads(payload.decode("utf-8"))
    assert decoded["current_phase"] == "EW_LEFT"


def test_runtime_ignores_invalid_command_payload() -> None:
    runtime = EdgeEmulatorRuntime(city_id="seoul-demo", intersection_id="ICN-0042")

    result = runtime.handle_command_payload(b"{invalid-json}")

    assert result is None
    _, payload = runtime.build_status_message()
    decoded = json.loads(payload.decode("utf-8"))
    assert decoded["current_phase"] == "NS_THROUGH"


def test_runtime_applies_tod_plan_command_and_switches_mode() -> None:
    runtime = EdgeEmulatorRuntime(city_id="seoul-demo", intersection_id="ICN-0042")

    runtime.handle_command_payload(
        json.dumps(
            {
                "action": "apply_tod_plan",
                "plan_id": "TOD-001",
                "phase": "FLASH",
            }
        ).encode("utf-8")
    )

    _, payload = runtime.build_status_message()
    decoded = json.loads(payload.decode("utf-8"))
    assert decoded["controller_mode"] == "tod"
    assert decoded["active_plan_id"] == "TOD-001"


def test_runtime_applies_evp_command_and_enters_priority_mode() -> None:
    runtime = EdgeEmulatorRuntime(city_id="seoul-demo", intersection_id="ICN-0042")

    runtime.handle_command_payload(
        json.dumps(
            {
                "action": "evp_preempt",
                "vehicle_id": "EV-119",
                "phase": "NS_THROUGH",
            }
        ).encode("utf-8")
    )

    _, payload = runtime.build_status_message()
    decoded = json.loads(payload.decode("utf-8"))
    assert decoded["controller_mode"] == "priority"
    assert decoded["priority_state"]["vehicle_id"] == "EV-119"
