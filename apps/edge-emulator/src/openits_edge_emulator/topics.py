from __future__ import annotations


def command_topic(city_id: str, intersection_id: str) -> str:
    return f"openits/{city_id}/{intersection_id}/command"


def status_topic(city_id: str, intersection_id: str) -> str:
    return f"openits/{city_id}/{intersection_id}/status"
