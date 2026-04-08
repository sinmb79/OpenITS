from fastapi.testclient import TestClient
import sqlite3

from openits_server.config import AppSettings
from openits_server.main import create_app


def test_health_endpoint_returns_phase0a_metadata() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "phase": "0A",
        "services": {
            "api": "online",
            "mqtt": "configured",
            "database": "configured",
        },
    }


def test_list_intersections_returns_seeded_intersection() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/intersections")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["items"][0]["intersection_id"] == "ICN-0042"
    assert body["items"][0]["controller_mode"] == "mock"


def test_topic_contracts_route_returns_wildcard_subscriptions() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/contracts/topics")

    assert response.status_code == 200
    assert response.json()["subscriptions"] == [
        "openits/seoul-demo/+/status",
        "openits/seoul-demo/+/detectors",
    ]


def test_live_intersections_websocket_sends_current_snapshot() -> None:
    client = TestClient(create_app())

    with client.websocket_connect("/ws/intersections/live") as websocket:
        payload = websocket.receive_json()

    assert payload["type"] == "snapshot"
    assert payload["count"] == 1
    assert payload["items"][0]["intersection_id"] == "ICN-0042"


def test_submit_force_phase_command_returns_accepted_response() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/intersections/ICN-0042/commands",
        json={
            "action": "force_phase",
            "phase": "EW_LEFT",
            "issuer_id": "dashboard-operator",
        },
        headers={"x-openits-command-key": "openits-phase0a-dev-key"},
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["status"] == "accepted"
    assert payload["intersection_id"] == "ICN-0042"
    assert payload["topic"] == "openits/seoul-demo/ICN-0042/command"
    assert payload["payload"]["phase"] == "EW_LEFT"


def test_submit_force_phase_command_requires_dev_command_key() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/intersections/ICN-0042/commands",
        json={
            "action": "force_phase",
            "phase": "EW_LEFT",
            "issuer_id": "dashboard-operator",
        },
    )

    assert response.status_code == 403


def test_detector_history_endpoint_returns_recorded_events(tmp_path) -> None:
    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{tmp_path / 'openits.db'}",
        mqtt_host="localhost",
        mqtt_port=1883,
    )
    client = TestClient(create_app(settings))
    client.app.state.database.upsert_intersection_status(
        {
            "intersection_id": "ICN-0042",
            "current_phase": "EW_LEFT",
            "controller_mode": "mock",
            "detectors": [{"id": "D1-NB", "occupied": True, "volume": 12}],
        }
    )

    response = client.get("/api/v1/intersections/ICN-0042/detector-events")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["items"][0]["detector_id"] == "D1-NB"


def test_command_audit_endpoint_returns_logged_commands(tmp_path) -> None:
    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{tmp_path / 'openits.db'}",
        mqtt_host="localhost",
        mqtt_port=1883,
    )
    client = TestClient(create_app(settings))
    client.post(
        "/api/v1/intersections/ICN-0042/commands",
        json={
            "action": "force_phase",
            "phase": "EW_LEFT",
            "issuer_id": "dashboard-operator",
        },
        headers={"x-openits-command-key": "openits-phase0a-dev-key"},
    )

    response = client.get("/api/v1/intersections/ICN-0042/audit")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["items"][0]["action"] == "force_phase"


def test_tod_preview_endpoint_returns_cycle_length_and_segments() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/plans/tod-preview",
        json={
            "hourly_volumes": [40, 55, 210, 240, 700, 760],
            "lost_time_seconds": 16,
            "critical_flow_sum": 0.8,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["cycle_length"] == 145
    assert body["segments"][0]["band"] == "LOW"
    assert body["segments"][-1]["band"] == "HIGH"


def test_cors_preflight_allows_dashboard_origin() -> None:
    client = TestClient(create_app())

    response = client.options(
        "/api/v1/intersections",
        headers={
            "origin": "http://localhost:3000",
            "access-control-request-method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_certificate_headers_authorize_control_command(tmp_path) -> None:
    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{tmp_path / 'openits.db'}",
        mqtt_host="localhost",
        mqtt_port=1883,
        command_api_key="disabled-dev-key",
        operator_certificates_json='[{"operator_id":"tmc-chief","role":"admin","fingerprint":"CERT-001"}]',
    )
    client = TestClient(create_app(settings))

    response = client.post(
        "/api/v1/intersections/ICN-0042/commands",
        json={
            "action": "force_phase",
            "phase": "EW_LEFT",
            "issuer_id": "tmc-chief",
        },
        headers={
            "x-openits-operator-id": "tmc-chief",
            "x-openits-operator-role": "admin",
            "x-openits-cert-fingerprint": "CERT-001",
        },
    )

    assert response.status_code == 202
    assert response.json()["status"] == "accepted"


def test_save_tod_plan_and_list_saved_plans(tmp_path) -> None:
    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{tmp_path / 'openits.db'}",
        mqtt_host="localhost",
        mqtt_port=1883,
    )
    client = TestClient(create_app(settings))

    save_response = client.post(
        "/api/v1/plans/tod",
        json={
            "name": "Morning Peak",
            "corridor_id": "C-seoul-01",
            "hourly_volumes": [80, 120, 300, 720],
            "lost_time_seconds": 14,
            "critical_flow_sum": 0.72,
            "created_by": "planner-1",
        },
        headers={"x-openits-command-key": "openits-phase0a-dev-key"},
    )
    list_response = client.get("/api/v1/plans/tod")

    assert save_response.status_code == 201
    saved = save_response.json()
    assert saved["name"] == "Morning Peak"
    assert list_response.status_code == 200
    assert list_response.json()["count"] == 1


def test_deploy_saved_tod_plan_marks_plan_deployed(tmp_path) -> None:
    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{tmp_path / 'openits.db'}",
        mqtt_host="localhost",
        mqtt_port=1883,
    )
    client = TestClient(create_app(settings))
    save_response = client.post(
        "/api/v1/plans/tod",
        json={
            "name": "Midday",
            "corridor_id": "C-seoul-02",
            "hourly_volumes": [90, 160, 220],
            "lost_time_seconds": 14,
            "critical_flow_sum": 0.64,
            "created_by": "planner-1",
        },
        headers={"x-openits-command-key": "openits-phase0a-dev-key"},
    )
    plan_id = save_response.json()["plan_id"]

    deploy_response = client.post(
        f"/api/v1/plans/tod/{plan_id}/deploy",
        json={
            "intersection_id": "ICN-0042",
            "issuer_id": "planner-1",
        },
        headers={"x-openits-command-key": "openits-phase0a-dev-key"},
    )

    assert deploy_response.status_code == 202
    assert deploy_response.json()["plan"]["status"] == "deployed"
    assert deploy_response.json()["command"]["payload"]["action"] == "apply_tod_plan"


def test_detector_analytics_endpoint_returns_aggregates(tmp_path) -> None:
    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{tmp_path / 'openits.db'}",
        mqtt_host="localhost",
        mqtt_port=1883,
    )
    client = TestClient(create_app(settings))
    client.app.state.database.upsert_intersection_status(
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

    response = client.get("/api/v1/intersections/ICN-0042/detector-analytics?window_minutes=120")

    assert response.status_code == 200
    assert response.json()["sample_count"] == 2
    assert response.json()["peak_volume"] == 9


def test_submit_evp_request_returns_priority_command(tmp_path) -> None:
    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{tmp_path / 'openits.db'}",
        mqtt_host="localhost",
        mqtt_port=1883,
    )
    client = TestClient(create_app(settings))

    response = client.post(
        "/api/v1/intersections/ICN-0042/evp/requests",
        json={
            "vehicle_id": "EV-119",
            "requested_phase": "NS_THROUGH",
            "route_id": "fire-west",
            "priority_strategy": "preempt",
            "issuer_id": "dispatch-1",
        },
        headers={"x-openits-command-key": "openits-phase0a-dev-key"},
    )

    assert response.status_code == 202
    assert response.json()["command"]["payload"]["action"] == "evp_preempt"
    assert response.json()["event"]["vehicle_id"] == "EV-119"


def test_priority_events_endpoint_returns_logged_evp(tmp_path) -> None:
    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{tmp_path / 'openits.db'}",
        mqtt_host="localhost",
        mqtt_port=1883,
    )
    client = TestClient(create_app(settings))
    client.post(
        "/api/v1/intersections/ICN-0042/evp/requests",
        json={
            "vehicle_id": "EV-119",
            "requested_phase": "NS_THROUGH",
            "route_id": "fire-west",
            "priority_strategy": "preempt",
            "issuer_id": "dispatch-1",
        },
        headers={"x-openits-command-key": "openits-phase0a-dev-key"},
    )

    response = client.get("/api/v1/intersections/ICN-0042/priority-events")

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["items"][0]["vehicle_id"] == "EV-119"


def test_protected_zone_preview_returns_recommended_window() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/intersections/ICN-0042/protected-zone/preview",
        json={
            "requested_phase": "NS_LEFT",
            "ingress_seconds": 8,
            "clearance_seconds": 14,
            "queue_flush_seconds": 11,
        },
    )

    assert response.status_code == 200
    assert response.json()["protected_window_seconds"] == 33
    assert response.json()["recommended_phase"] == "NS_LEFT"


def test_list_intersections_reads_from_configured_database(tmp_path) -> None:
    database_path = tmp_path / "openits.db"
    connection = sqlite3.connect(database_path)
    connection.execute(
        """
        CREATE TABLE intersections (
            intersection_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            controller_mode TEXT NOT NULL,
            current_phase TEXT NOT NULL,
            detector_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    connection.execute(
        """
        INSERT INTO intersections (
            intersection_id, name, latitude, longitude, controller_mode, current_phase, detector_count
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        ("BUS-9000", "Busan Test Intersection", 35.1796, 129.0756, "shadow", "FLASH", 2),
    )
    connection.commit()
    connection.close()

    settings = AppSettings(
        database_url=f"sqlite+pysqlite:///{database_path}",
        mqtt_host="localhost",
        mqtt_port=1883,
    )
    client = TestClient(create_app(settings))

    response = client.get("/api/v1/intersections")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["items"][0]["intersection_id"] == "BUS-9000"
    assert body["items"][0]["name"] == "Busan Test Intersection"
