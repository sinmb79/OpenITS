from openits_edge_emulator.controller import KpaMockController


def test_controller_bootstraps_with_default_phase() -> None:
    controller = KpaMockController(intersection_id="ICN-0042")

    snapshot = controller.snapshot()

    assert snapshot["intersection_id"] == "ICN-0042"
    assert snapshot["current_phase"] == "NS_THROUGH"
    assert snapshot["detectors"][0]["id"] == "D1-NB"


def test_controller_applies_force_phase_command() -> None:
    controller = KpaMockController(intersection_id="ICN-0042")

    controller.apply_command({"action": "force_phase", "phase": "EW_LEFT"})

    snapshot = controller.snapshot()
    assert snapshot["current_phase"] == "EW_LEFT"
    assert snapshot["last_command"]["action"] == "force_phase"
