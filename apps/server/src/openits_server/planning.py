from __future__ import annotations


def compute_webster_cycle_length(lost_time_seconds: int, critical_flow_sum: float) -> int:
    bounded_flow = min(max(critical_flow_sum, 0.01), 0.95)
    cycle_length = (1.5 * lost_time_seconds + 5) / (1 - bounded_flow)
    return int(round(cycle_length))


def classify_volume_band(volume: int) -> str:
    if volume < 200:
        return "LOW"
    if volume < 600:
        return "MEDIUM"
    return "HIGH"


def generate_tod_plan(hourly_volumes: list[int]) -> list[dict[str, int | str]]:
    if not hourly_volumes:
        return []

    segments: list[dict[str, int | str]] = []
    start_hour = 0
    current_band = classify_volume_band(hourly_volumes[0])

    for hour, volume in enumerate(hourly_volumes[1:], start=1):
        next_band = classify_volume_band(volume)
        if next_band == current_band:
            continue
        segments.append(
            {
                "start_hour": start_hour,
                "end_hour": hour - 1,
                "band": current_band,
            }
        )
        start_hour = hour
        current_band = next_band

    segments.append(
        {
            "start_hour": start_hour,
            "end_hour": len(hourly_volumes) - 1,
            "band": current_band,
        }
    )
    return segments


def materialize_tod_plan(
    name: str,
    corridor_id: str,
    hourly_volumes: list[int],
    lost_time_seconds: int,
    critical_flow_sum: float,
    created_by: str,
) -> dict[str, object]:
    return {
        "name": name,
        "corridor_id": corridor_id,
        "cycle_length": compute_webster_cycle_length(
            lost_time_seconds=lost_time_seconds,
            critical_flow_sum=critical_flow_sum,
        ),
        "hourly_volumes": hourly_volumes,
        "segments": generate_tod_plan(hourly_volumes),
        "created_by": created_by,
    }


def build_tod_deployment_command(
    plan_id: str,
    intersection_id: str,
    issuer_id: str,
) -> dict[str, str]:
    return {
        "action": "apply_tod_plan",
        "plan_id": plan_id,
        "intersection_id": intersection_id,
        "issuer_id": issuer_id,
        "phase": "TOD_PLAN",
    }


def build_evp_command(
    vehicle_id: str,
    requested_phase: str,
    route_id: str,
    priority_strategy: str,
    issuer_id: str,
) -> dict[str, str]:
    return {
        "action": "evp_preempt",
        "vehicle_id": vehicle_id,
        "phase": requested_phase,
        "route_id": route_id,
        "priority_strategy": priority_strategy,
        "issuer_id": issuer_id,
    }


def build_protected_zone_plan(
    requested_phase: str,
    ingress_seconds: int,
    clearance_seconds: int,
    queue_flush_seconds: int,
) -> dict[str, int | str]:
    protected_window_seconds = ingress_seconds + clearance_seconds + queue_flush_seconds
    return {
        "requested_phase": requested_phase,
        "recommended_phase": requested_phase,
        "ingress_hold_seconds": ingress_seconds,
        "protected_window_seconds": protected_window_seconds,
        "recovery_seconds": clearance_seconds,
    }
