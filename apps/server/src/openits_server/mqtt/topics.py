from __future__ import annotations

from dataclasses import dataclass

TOPIC_PREFIX = "openits"
ALLOWED_CHANNELS = {"status", "command", "detectors", "events"}


@dataclass(slots=True, frozen=True)
class TopicDescriptor:
    city_id: str
    intersection_id: str
    channel: str


def build_topic(city_id: str, intersection_id: str, channel: str) -> str:
    if channel not in ALLOWED_CHANNELS:
        raise ValueError(f"Unsupported channel: {channel}")
    return f"{TOPIC_PREFIX}/{city_id}/{intersection_id}/{channel}"


def parse_topic(topic: str) -> TopicDescriptor:
    parts = topic.split("/")
    if len(parts) != 4 or parts[0] != TOPIC_PREFIX:
        raise ValueError(f"Invalid OpenITS topic: {topic}")
    _, city_id, intersection_id, channel = parts
    if channel not in ALLOWED_CHANNELS:
        raise ValueError(f"Unsupported channel: {channel}")
    return TopicDescriptor(city_id=city_id, intersection_id=intersection_id, channel=channel)
