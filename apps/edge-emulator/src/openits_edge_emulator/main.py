from __future__ import annotations

import os

from openits_edge_emulator.runtime import EdgeEmulatorRuntime


def main() -> None:
    city_id = os.getenv("OPENITS_CITY_ID", "seoul-demo")
    intersection_id = os.getenv("OPENITS_INTERSECTION_ID", "ICN-0042")
    runtime = EdgeEmulatorRuntime(
        city_id=city_id,
        intersection_id=intersection_id,
        mqtt_host=os.getenv("OPENITS_MQTT_HOST", "mosquitto"),
        mqtt_port=int(os.getenv("OPENITS_MQTT_PORT", "1883")),
        publish_interval_seconds=int(os.getenv("OPENITS_EMULATOR_INTERVAL", "5")),
    )

    if os.getenv("OPENITS_EMULATOR_ONESHOT", "1") == "1":
        topic, payload = runtime.build_status_message()
        print(f"[openits-edge] ready: openits/{city_id}/{intersection_id}/command")
        print(f"[openits-edge] publishing: {topic}")
        print(payload.decode("utf-8"))
        return

    runtime.run_forever()


if __name__ == "__main__":
    main()
