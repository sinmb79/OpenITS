import json
from pathlib import Path

from openits_server.config import AppSettings
from openits_server.db import DatabaseRuntime
from openits_server.mqtt.bridge import MQTTBridge


def test_connection_metadata_exposes_wildcard_subscriptions() -> None:
    bridge = MQTTBridge(AppSettings(city_id="seoul-demo"))

    metadata = bridge.connection_metadata()

    assert metadata["subscriptions"] == [
        "openits/seoul-demo/+/status",
        "openits/seoul-demo/+/detectors",
    ]


def test_status_message_updates_database_runtime(tmp_path: Path) -> None:
    runtime = DatabaseRuntime(f"sqlite+pysqlite:///{tmp_path / 'openits.db'}")
    runtime.bootstrap()
    bridge = MQTTBridge(AppSettings(city_id="seoul-demo"))

    bridge.handle_status_message(
        "openits/seoul-demo/BUS-9000/status",
        json.dumps(
            {
                "intersection_id": "BUS-9000",
                "name": "Busan Live Feed",
                "latitude": 35.1796,
                "longitude": 129.0756,
                "controller_mode": "live-mock",
                "current_phase": "EW_LEFT",
                "detectors": [{"id": "D1", "occupied": True, "volume": 9}],
            }
        ).encode("utf-8"),
        runtime,
    )

    intersections = runtime.list_intersections()
    live_item = next(item for item in intersections if item.intersection_id == "BUS-9000")
    assert live_item.name == "Busan Live Feed"
    assert live_item.current_phase == "EW_LEFT"
    assert live_item.detector_count == 1
