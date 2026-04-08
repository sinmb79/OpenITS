from __future__ import annotations

from dataclasses import dataclass
import json
import time
from typing import Any

from openits_edge_emulator.controller import KpaMockController
from openits_edge_emulator.kpa_protocol import encode_status_frame
from openits_edge_emulator.topics import command_topic, status_topic


@dataclass(slots=True)
class EdgeEmulatorRuntime:
    city_id: str
    intersection_id: str
    mqtt_host: str = "mosquitto"
    mqtt_port: int = 1883
    publish_interval_seconds: int = 5
    controller: KpaMockController | None = None
    client: Any | None = None

    def __post_init__(self) -> None:
        if self.controller is None:
            self.controller = KpaMockController(intersection_id=self.intersection_id)

    def build_status_message(self) -> tuple[str, bytes]:
        assert self.controller is not None
        snapshot = self.controller.snapshot()
        snapshot["kpa_frame_hex"] = encode_status_frame(
            snapshot["intersection_id"],
            snapshot["current_phase"],
            len(snapshot["detectors"]),
        ).hex()
        return status_topic(self.city_id, self.intersection_id), json.dumps(snapshot).encode("utf-8")

    def handle_command_payload(self, payload_bytes: bytes) -> dict[str, Any]:
        try:
            command = json.loads(payload_bytes.decode("utf-8"))
        except json.JSONDecodeError:
            return None
        assert self.controller is not None
        self.controller.apply_command(command)
        return command

    def create_client(self):
        try:
            import paho.mqtt.client as mqtt
        except ModuleNotFoundError:
            return None

        client = mqtt.Client(client_id=f"{self.city_id}-{self.intersection_id}-edge")
        return client

    def start(self) -> bool:
        client = self.create_client()
        if client is None:
            return False

        def on_connect(client, _userdata, _flags, _reason_code, _properties=None):
            client.subscribe(command_topic(self.city_id, self.intersection_id))
            topic, payload = self.build_status_message()
            client.publish(topic, payload)

        def on_message(client, _userdata, message):
            self.handle_command_payload(message.payload)
            topic, payload = self.build_status_message()
            client.publish(topic, payload)

        client.on_connect = on_connect
        client.on_message = on_message
        client.connect_async(self.mqtt_host, self.mqtt_port, keepalive=30)
        client.loop_start()
        self.client = client
        return True

    def stop(self) -> None:
        if self.client is None:
            return
        self.client.loop_stop()
        self.client.disconnect()
        self.client = None

    def run_forever(self) -> None:
        started = self.start()
        topic, payload = self.build_status_message()
        print(f"[openits-edge] ready: {command_topic(self.city_id, self.intersection_id)}")
        print(f"[openits-edge] publishing: {topic}")
        print(payload.decode("utf-8"))

        if not started:
            return

        try:
            while True:
                topic, payload = self.build_status_message()
                assert self.client is not None
                self.client.publish(topic, payload)
                time.sleep(self.publish_interval_seconds)
        finally:
            self.stop()
