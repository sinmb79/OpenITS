from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

from openits_server.config import AppSettings
from openits_server.db import DatabaseRuntime
from openits_server.mqtt.topics import TOPIC_PREFIX, build_topic, parse_topic


@dataclass(slots=True)
class MQTTBridge:
    settings: AppSettings
    client: Any | None = None

    def connection_metadata(self) -> dict[str, Any]:
        return {
            "host": self.settings.mqtt_host,
            "port": self.settings.mqtt_port,
            "keepalive": self.settings.mqtt_keepalive,
            "subscriptions": [
                self.subscription_topic("status"),
                self.subscription_topic("detectors"),
            ],
        }

    def subscription_topic(self, channel: str) -> str:
        return f"{TOPIC_PREFIX}/{self.settings.city_id}/+/{channel}"

    def create_client(self):
        try:
            import paho.mqtt.client as mqtt
        except ModuleNotFoundError:
            return None

        client = mqtt.Client(client_id=f"{self.settings.city_id}-server")
        return client

    def handle_status_message(
        self,
        topic: str,
        payload_bytes: bytes,
        database: DatabaseRuntime,
    ) -> dict[str, Any]:
        descriptor = parse_topic(topic)
        if descriptor.channel != "status":
            raise ValueError(f"Expected status topic, got {descriptor.channel}")

        payload = json.loads(payload_bytes.decode("utf-8"))
        payload.setdefault("intersection_id", descriptor.intersection_id)
        database.upsert_intersection_status(payload)
        return payload

    def publish_command(
        self,
        intersection_id: str,
        payload: dict[str, object],
    ) -> dict[str, object]:
        topic = build_topic(self.settings.city_id, intersection_id, "command")
        delivered = False
        if self.client is not None:
            try:
                result = self.client.publish(topic, json.dumps(payload).encode("utf-8"))
                delivered = bool(getattr(result, "rc", 1) == 0)
            except Exception:
                delivered = False
        return {
            "status": "accepted",
            "intersection_id": intersection_id,
            "topic": topic,
            "payload": payload,
            "delivered": delivered,
        }

    def start(self, database: DatabaseRuntime) -> bool:
        client = self.create_client()
        if client is None:
            return False

        def on_connect(client, _userdata, _flags, _reason_code, _properties=None):
            for topic in self.connection_metadata()["subscriptions"]:
                client.subscribe(topic)

        def on_message(_client, _userdata, message):
            descriptor = parse_topic(message.topic)
            if descriptor.channel == "status":
                self.handle_status_message(message.topic, message.payload, database)

        client.on_connect = on_connect
        client.on_message = on_message
        client.connect_async(
            host=self.settings.mqtt_host,
            port=self.settings.mqtt_port,
            keepalive=self.settings.mqtt_keepalive,
        )
        client.loop_start()
        self.client = client
        return True

    def stop(self) -> None:
        if self.client is None:
            return
        self.client.loop_stop()
        self.client.disconnect()
        self.client = None
