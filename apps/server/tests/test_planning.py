from openits_server.planning import (
    build_protected_zone_plan,
    build_tod_deployment_command,
    compute_webster_cycle_length,
    generate_tod_plan,
    materialize_tod_plan,
)


def test_compute_webster_cycle_length_uses_standard_formula() -> None:
    cycle_length = compute_webster_cycle_length(lost_time_seconds=16, critical_flow_sum=0.8)

    assert cycle_length == 145


def test_generate_tod_plan_groups_adjacent_hours_by_volume_band() -> None:
    plan = generate_tod_plan([40, 55, 210, 240, 700, 760])

    assert plan == [
        {"start_hour": 0, "end_hour": 1, "band": "LOW"},
        {"start_hour": 2, "end_hour": 3, "band": "MEDIUM"},
        {"start_hour": 4, "end_hour": 5, "band": "HIGH"},
    ]


def test_materialize_tod_plan_creates_named_plan_payload() -> None:
    plan = materialize_tod_plan(
        name="AM Peak",
        corridor_id="C-seoul-01",
        hourly_volumes=[80, 120, 320, 740],
        lost_time_seconds=14,
        critical_flow_sum=0.72,
        created_by="planner-1",
    )

    assert plan["name"] == "AM Peak"
    assert plan["corridor_id"] == "C-seoul-01"
    assert plan["cycle_length"] == 93
    assert plan["segments"][-1]["band"] == "HIGH"


def test_build_tod_deployment_command_embeds_plan_identity() -> None:
    command = build_tod_deployment_command(
        plan_id="TOD-001",
        intersection_id="ICN-0042",
        issuer_id="planner-1",
    )

    assert command == {
        "action": "apply_tod_plan",
        "plan_id": "TOD-001",
        "intersection_id": "ICN-0042",
        "issuer_id": "planner-1",
        "phase": "TOD_PLAN",
    }


def test_build_protected_zone_plan_computes_clearance_window() -> None:
    preview = build_protected_zone_plan(
        requested_phase="NS_LEFT",
        ingress_seconds=8,
        clearance_seconds=14,
        queue_flush_seconds=11,
    )

    assert preview["requested_phase"] == "NS_LEFT"
    assert preview["protected_window_seconds"] == 33
    assert preview["recovery_seconds"] == 14
