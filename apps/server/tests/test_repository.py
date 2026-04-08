from pathlib import Path

from openits_server.db import DatabaseRuntime


def test_database_runtime_bootstraps_and_lists_seeded_intersection(tmp_path: Path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'openits.db'}"
    runtime = DatabaseRuntime(database_url=database_url)

    runtime.bootstrap()

    intersections = runtime.list_intersections()

    assert len(intersections) == 1
    assert intersections[0].intersection_id == "ICN-0042"
    assert intersections[0].name == "Songdo Demo Intersection"


def test_status_upsert_persists_detector_history(tmp_path: Path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'openits.db'}"
    runtime = DatabaseRuntime(database_url=database_url)
    runtime.bootstrap()

    runtime.upsert_intersection_status(
        {
            "intersection_id": "ICN-0042",
            "current_phase": "EW_LEFT",
            "controller_mode": "mock",
            "detectors": [
                {"id": "D1-NB", "occupied": True, "volume": 9},
                {"id": "D2-SB", "occupied": False, "volume": 3},
            ],
        }
    )

    events = runtime.list_detector_events("ICN-0042")

    assert len(events) == 2
    assert events[0].detector_id == "D2-SB"
    assert events[1].detector_id == "D1-NB"


def test_record_command_audit_persists_log_entry(tmp_path: Path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'openits.db'}"
    runtime = DatabaseRuntime(database_url=database_url)
    runtime.bootstrap()

    runtime.record_command_audit(
        intersection_id="ICN-0042",
        action="force_phase",
        issuer_id="dashboard-operator",
        phase="EW_LEFT",
        delivered=False,
    )

    logs = runtime.list_command_audit("ICN-0042")

    assert len(logs) == 1
    assert logs[0].issuer_id == "dashboard-operator"
    assert logs[0].phase == "EW_LEFT"


def test_save_tod_plan_persists_latest_plan_snapshot(tmp_path: Path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'openits.db'}"
    runtime = DatabaseRuntime(database_url=database_url)
    runtime.bootstrap()

    plan = runtime.save_tod_plan(
        name="Morning Peak",
        corridor_id="C-seoul-01",
        cycle_length=120,
        hourly_volumes=[120, 180, 450],
        segments=[
            {"start_hour": 0, "end_hour": 1, "band": "LOW"},
            {"start_hour": 2, "end_hour": 2, "band": "MEDIUM"},
        ],
        created_by="planner-1",
    )

    plans = runtime.list_tod_plans()

    assert len(plans) == 1
    assert plans[0].plan_id == plan.plan_id
    assert plans[0].status == "draft"
    assert plans[0].corridor_id == "C-seoul-01"


def test_mark_tod_plan_deployed_updates_status_and_timestamp(tmp_path: Path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'openits.db'}"
    runtime = DatabaseRuntime(database_url=database_url)
    runtime.bootstrap()

    plan = runtime.save_tod_plan(
        name="Midday Flow",
        corridor_id="C-seoul-02",
        cycle_length=96,
        hourly_volumes=[80, 120, 210],
        segments=[{"start_hour": 0, "end_hour": 2, "band": "LOW"}],
        created_by="planner-1",
    )

    deployed = runtime.mark_tod_plan_deployed(plan.plan_id)

    assert deployed.plan_id == plan.plan_id
    assert deployed.status == "deployed"
    assert deployed.last_deployed_at is not None


def test_record_priority_event_persists_evp_entry(tmp_path: Path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'openits.db'}"
    runtime = DatabaseRuntime(database_url=database_url)
    runtime.bootstrap()

    runtime.record_priority_event(
        intersection_id="ICN-0042",
        vehicle_id="EV-119",
        requested_phase="NS_THROUGH",
        route_id="fire-west",
        priority_strategy="preempt",
        issued_by="operator-1",
        command_status="accepted",
    )

    events = runtime.list_priority_events("ICN-0042")

    assert len(events) == 1
    assert events[0].vehicle_id == "EV-119"
    assert events[0].priority_strategy == "preempt"


def test_detector_analytics_summarizes_recent_samples(tmp_path: Path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'openits.db'}"
    runtime = DatabaseRuntime(database_url=database_url)
    runtime.bootstrap()

    runtime.upsert_intersection_status(
        {
            "intersection_id": "ICN-0042",
            "current_phase": "EW_LEFT",
            "controller_mode": "mock",
            "detectors": [
                {"id": "D1-NB", "occupied": True, "volume": 9},
                {"id": "D2-SB", "occupied": False, "volume": 3},
            ],
        }
    )
    runtime.upsert_intersection_status(
        {
            "intersection_id": "ICN-0042",
            "current_phase": "NS_THROUGH",
            "controller_mode": "mock",
            "detectors": [
                {"id": "D1-NB", "occupied": True, "volume": 15},
            ],
        }
    )

    analytics = runtime.get_detector_analytics("ICN-0042", window_minutes=120)

    assert analytics.sample_count == 3
    assert analytics.occupied_count == 2
    assert analytics.peak_volume == 15
