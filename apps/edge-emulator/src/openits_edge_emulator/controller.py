from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class KpaMockController:
    intersection_id: str
    current_phase: str = "NS_THROUGH"
    controller_mode: str = "mock"
    active_plan_id: str | None = None
    priority_state: dict[str, str] | None = None
    last_command: dict[str, Any] = field(default_factory=dict)

    def snapshot(self) -> dict[str, Any]:
        return {
            "intersection_id": self.intersection_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "controller_mode": self.controller_mode,
            "current_phase": self.current_phase,
            "active_plan_id": self.active_plan_id,
            "priority_state": self.priority_state,
            "detectors": [
                {"id": "D1-NB", "lane": "NB-through-1", "occupied": True, "volume": 7},
                {"id": "D2-SB", "lane": "SB-through-1", "occupied": False, "volume": 5},
            ],
            "last_command": self.last_command,
        }

    def apply_command(self, command: dict[str, Any]) -> None:
        action = command.get("action")
        if action == "force_phase":
            self.current_phase = str(command.get("phase", self.current_phase))
            self.controller_mode = "mock"
            self.priority_state = None
        elif action == "apply_tod_plan":
            self.current_phase = str(command.get("phase", self.current_phase))
            self.controller_mode = "tod"
            self.active_plan_id = str(command.get("plan_id", "TOD-UNKNOWN"))
            self.priority_state = None
        elif action == "evp_preempt":
            self.current_phase = str(command.get("phase", self.current_phase))
            self.controller_mode = "priority"
            self.priority_state = {
                "vehicle_id": str(command.get("vehicle_id", "unknown")),
                "strategy": str(command.get("priority_strategy", "preempt")),
            }
        self.last_command = command
