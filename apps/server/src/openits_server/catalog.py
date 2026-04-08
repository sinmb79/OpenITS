from __future__ import annotations

from openits_server.api.models import IntersectionSummary


def seeded_intersections() -> list[IntersectionSummary]:
    return [
        IntersectionSummary(
            intersection_id="ICN-0042",
            name="Songdo Demo Intersection",
            latitude=37.3925,
            longitude=126.6393,
            controller_mode="mock",
            current_phase="NS_THROUGH",
            detector_count=4,
        )
    ]
