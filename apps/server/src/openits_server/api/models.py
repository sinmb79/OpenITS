from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class IntersectionSummary(BaseModel):
    intersection_id: str = Field(..., description="Stable intersection identifier")
    name: str
    latitude: float
    longitude: float
    controller_mode: str
    current_phase: str
    detector_count: int


class IntersectionListResponse(BaseModel):
    count: int
    items: list[IntersectionSummary]


class HealthStatusResponse(BaseModel):
    status: str
    phase: str
    services: dict[str, str]


class CommandRequest(BaseModel):
    action: str
    phase: str
    issuer_id: str


class CommandResponse(BaseModel):
    status: str
    intersection_id: str
    topic: str
    payload: dict[str, object]
    delivered: bool


class DetectorEventEntry(BaseModel):
    detector_id: str
    occupied: bool
    volume: int
    observed_at: datetime


class DetectorEventListResponse(BaseModel):
    count: int
    items: list[DetectorEventEntry]


class DetectorAnalyticsResponse(BaseModel):
    intersection_id: str
    window_minutes: int
    sample_count: int
    occupied_count: int
    occupancy_rate: float
    average_volume: float
    peak_volume: int


class CommandAuditEntry(BaseModel):
    action: str
    issuer_id: str
    phase: str
    delivered: bool
    created_at: datetime


class CommandAuditListResponse(BaseModel):
    count: int
    items: list[CommandAuditEntry]


class TodPreviewRequest(BaseModel):
    hourly_volumes: list[int]
    lost_time_seconds: int
    critical_flow_sum: float


class TodPlanSegment(BaseModel):
    start_hour: int
    end_hour: int
    band: str


class TodPreviewResponse(BaseModel):
    cycle_length: int
    segments: list[TodPlanSegment]


class SavedTodPlan(BaseModel):
    plan_id: str
    name: str
    corridor_id: str
    status: str
    cycle_length: int
    hourly_volumes: list[int]
    segments: list[TodPlanSegment]
    created_by: str
    created_at: datetime
    last_deployed_at: datetime | None = None


class SavedTodPlanListResponse(BaseModel):
    count: int
    items: list[SavedTodPlan]


class SaveTodPlanRequest(BaseModel):
    name: str
    corridor_id: str
    hourly_volumes: list[int]
    lost_time_seconds: int
    critical_flow_sum: float
    created_by: str


class DeployTodPlanRequest(BaseModel):
    intersection_id: str
    issuer_id: str


class DeployTodPlanResponse(BaseModel):
    plan: SavedTodPlan
    command: CommandResponse


class PriorityEventRequest(BaseModel):
    vehicle_id: str
    requested_phase: str
    route_id: str
    priority_strategy: str
    issuer_id: str


class PriorityEventEntry(BaseModel):
    vehicle_id: str
    requested_phase: str
    route_id: str
    priority_strategy: str
    command_status: str
    issued_by: str
    created_at: datetime


class PriorityEventListResponse(BaseModel):
    count: int
    items: list[PriorityEventEntry]


class PriorityEventCommandResponse(BaseModel):
    event: PriorityEventEntry
    command: CommandResponse


class ProtectedZonePreviewRequest(BaseModel):
    requested_phase: str
    ingress_seconds: int
    clearance_seconds: int
    queue_flush_seconds: int


class ProtectedZonePreviewResponse(BaseModel):
    requested_phase: str
    recommended_phase: str
    ingress_hold_seconds: int
    protected_window_seconds: int
    recovery_seconds: int
