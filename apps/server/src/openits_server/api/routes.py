from __future__ import annotations

import asyncio

from fastapi import APIRouter, Header, HTTPException, WebSocket, status

from openits_server.api.models import (
    CommandAuditListResponse,
    CommandRequest,
    CommandResponse,
    DeployTodPlanRequest,
    DeployTodPlanResponse,
    DetectorAnalyticsResponse,
    DetectorEventListResponse,
    HealthStatusResponse,
    IntersectionListResponse,
    PriorityEventCommandResponse,
    PriorityEventListResponse,
    PriorityEventRequest,
    ProtectedZonePreviewRequest,
    ProtectedZonePreviewResponse,
    SaveTodPlanRequest,
    SavedTodPlan,
    SavedTodPlanListResponse,
    TodPreviewRequest,
    TodPreviewResponse,
)
from openits_server.auth import CommandAuthorizer
from openits_server.config import AppSettings
from openits_server.db import DatabaseRuntime
from openits_server.mqtt.bridge import MQTTBridge
from openits_server.planning import (
    build_evp_command,
    build_protected_zone_plan,
    build_tod_deployment_command,
    compute_webster_cycle_length,
    generate_tod_plan,
    materialize_tod_plan,
)


def create_router(
    settings: AppSettings,
    database: DatabaseRuntime,
    mqtt_bridge: MQTTBridge,
) -> APIRouter:
    router = APIRouter()
    authorizer = CommandAuthorizer(settings)

    def authorize_control(
        *,
        provided_key: str | None,
        operator_id: str | None,
        operator_role: str | None,
        cert_fingerprint: str | None,
    ):
        return authorizer.require_control_access(
            provided_key=provided_key,
            operator_id=operator_id,
            operator_role=operator_role,
            cert_fingerprint=cert_fingerprint,
        )

    @router.get("/health", response_model=HealthStatusResponse)
    def health() -> HealthStatusResponse:
        return HealthStatusResponse(
            status="ok",
            phase=settings.phase,
            services={
                "api": "online",
                "mqtt": "configured",
                "database": "configured",
            },
        )

    @router.get("/api/v1/intersections", response_model=IntersectionListResponse)
    def list_intersections() -> IntersectionListResponse:
        items = database.list_intersections()
        return IntersectionListResponse(count=len(items), items=items)

    @router.get("/api/v1/contracts/topics")
    def topic_contracts() -> dict[str, object]:
        return mqtt_bridge.connection_metadata()

    @router.post(
        "/api/v1/intersections/{intersection_id}/commands",
        response_model=CommandResponse,
        status_code=202,
    )
    def submit_command(
        intersection_id: str,
        command: CommandRequest,
        x_openits_command_key: str | None = Header(default=None),
        x_openits_operator_id: str | None = Header(default=None),
        x_openits_operator_role: str | None = Header(default=None),
        x_openits_cert_fingerprint: str | None = Header(default=None),
    ) -> CommandResponse:
        authorize_control(
            provided_key=x_openits_command_key,
            operator_id=x_openits_operator_id,
            operator_role=x_openits_operator_role,
            cert_fingerprint=x_openits_cert_fingerprint,
        )
        payload = command.model_dump()
        result = mqtt_bridge.publish_command(intersection_id, payload)
        database.record_command_audit(
            intersection_id=intersection_id,
            action=command.action,
            issuer_id=command.issuer_id,
            phase=command.phase,
            delivered=bool(result["delivered"]),
        )
        return CommandResponse.model_validate(result)

    @router.get(
        "/api/v1/intersections/{intersection_id}/detector-events",
        response_model=DetectorEventListResponse,
    )
    def detector_events(intersection_id: str) -> DetectorEventListResponse:
        items = database.list_detector_events(intersection_id)
        return DetectorEventListResponse(count=len(items), items=items)

    @router.get(
        "/api/v1/intersections/{intersection_id}/detector-analytics",
        response_model=DetectorAnalyticsResponse,
    )
    def detector_analytics(
        intersection_id: str,
        window_minutes: int = 60,
    ) -> DetectorAnalyticsResponse:
        return database.get_detector_analytics(intersection_id, window_minutes=window_minutes)

    @router.get(
        "/api/v1/intersections/{intersection_id}/audit",
        response_model=CommandAuditListResponse,
    )
    def command_audit(intersection_id: str) -> CommandAuditListResponse:
        items = database.list_command_audit(intersection_id)
        return CommandAuditListResponse(count=len(items), items=items)

    @router.get(
        "/api/v1/intersections/{intersection_id}/priority-events",
        response_model=PriorityEventListResponse,
    )
    def priority_events(intersection_id: str) -> PriorityEventListResponse:
        items = database.list_priority_events(intersection_id)
        return PriorityEventListResponse(count=len(items), items=items)

    @router.post(
        "/api/v1/intersections/{intersection_id}/evp/requests",
        response_model=PriorityEventCommandResponse,
        status_code=202,
    )
    def submit_evp_request(
        intersection_id: str,
        request: PriorityEventRequest,
        x_openits_command_key: str | None = Header(default=None),
        x_openits_operator_id: str | None = Header(default=None),
        x_openits_operator_role: str | None = Header(default=None),
        x_openits_cert_fingerprint: str | None = Header(default=None),
    ) -> PriorityEventCommandResponse:
        authorize_control(
            provided_key=x_openits_command_key,
            operator_id=x_openits_operator_id,
            operator_role=x_openits_operator_role,
            cert_fingerprint=x_openits_cert_fingerprint,
        )
        payload = build_evp_command(
            vehicle_id=request.vehicle_id,
            requested_phase=request.requested_phase,
            route_id=request.route_id,
            priority_strategy=request.priority_strategy,
            issuer_id=request.issuer_id,
        )
        command_result = CommandResponse.model_validate(
            mqtt_bridge.publish_command(intersection_id, payload)
        )
        database.record_command_audit(
            intersection_id=intersection_id,
            action=payload["action"],
            issuer_id=request.issuer_id,
            phase=request.requested_phase,
            delivered=command_result.delivered,
        )
        event = database.record_priority_event(
            intersection_id=intersection_id,
            vehicle_id=request.vehicle_id,
            requested_phase=request.requested_phase,
            route_id=request.route_id,
            priority_strategy=request.priority_strategy,
            issued_by=request.issuer_id,
            command_status=command_result.status,
        )
        return PriorityEventCommandResponse(event=event, command=command_result)

    @router.post(
        "/api/v1/intersections/{intersection_id}/protected-zone/preview",
        response_model=ProtectedZonePreviewResponse,
    )
    def protected_zone_preview(
        intersection_id: str,
        request: ProtectedZonePreviewRequest,
    ) -> ProtectedZonePreviewResponse:
        _ = intersection_id
        return ProtectedZonePreviewResponse.model_validate(
            build_protected_zone_plan(
                requested_phase=request.requested_phase,
                ingress_seconds=request.ingress_seconds,
                clearance_seconds=request.clearance_seconds,
                queue_flush_seconds=request.queue_flush_seconds,
            )
        )

    @router.post("/api/v1/plans/tod-preview", response_model=TodPreviewResponse)
    def tod_preview(request: TodPreviewRequest) -> TodPreviewResponse:
        return TodPreviewResponse(
            cycle_length=compute_webster_cycle_length(
                lost_time_seconds=request.lost_time_seconds,
                critical_flow_sum=request.critical_flow_sum,
            ),
            segments=generate_tod_plan(request.hourly_volumes),
        )

    @router.post("/api/v1/plans/tod", response_model=SavedTodPlan, status_code=201)
    def save_tod_plan(
        request: SaveTodPlanRequest,
        x_openits_command_key: str | None = Header(default=None),
        x_openits_operator_id: str | None = Header(default=None),
        x_openits_operator_role: str | None = Header(default=None),
        x_openits_cert_fingerprint: str | None = Header(default=None),
    ) -> SavedTodPlan:
        authorize_control(
            provided_key=x_openits_command_key,
            operator_id=x_openits_operator_id,
            operator_role=x_openits_operator_role,
            cert_fingerprint=x_openits_cert_fingerprint,
        )
        plan_payload = materialize_tod_plan(
            name=request.name,
            corridor_id=request.corridor_id,
            hourly_volumes=request.hourly_volumes,
            lost_time_seconds=request.lost_time_seconds,
            critical_flow_sum=request.critical_flow_sum,
            created_by=request.created_by,
        )
        return database.save_tod_plan(
            name=str(plan_payload["name"]),
            corridor_id=str(plan_payload["corridor_id"]),
            cycle_length=int(plan_payload["cycle_length"]),
            hourly_volumes=list(plan_payload["hourly_volumes"]),
            segments=list(plan_payload["segments"]),
            created_by=str(plan_payload["created_by"]),
        )

    @router.get("/api/v1/plans/tod", response_model=SavedTodPlanListResponse)
    def list_tod_plans() -> SavedTodPlanListResponse:
        items = database.list_tod_plans()
        return SavedTodPlanListResponse(count=len(items), items=items)

    @router.post("/api/v1/plans/tod/{plan_id}/deploy", response_model=DeployTodPlanResponse, status_code=202)
    def deploy_tod_plan(
        plan_id: str,
        request: DeployTodPlanRequest,
        x_openits_command_key: str | None = Header(default=None),
        x_openits_operator_id: str | None = Header(default=None),
        x_openits_operator_role: str | None = Header(default=None),
        x_openits_cert_fingerprint: str | None = Header(default=None),
    ) -> DeployTodPlanResponse:
        authorize_control(
            provided_key=x_openits_command_key,
            operator_id=x_openits_operator_id,
            operator_role=x_openits_operator_role,
            cert_fingerprint=x_openits_cert_fingerprint,
        )
        if database.get_tod_plan(plan_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
        command_payload = build_tod_deployment_command(
            plan_id=plan_id,
            intersection_id=request.intersection_id,
            issuer_id=request.issuer_id,
        )
        command = CommandResponse.model_validate(
            mqtt_bridge.publish_command(request.intersection_id, command_payload)
        )
        plan = database.mark_tod_plan_deployed(plan_id)
        database.record_command_audit(
            intersection_id=request.intersection_id,
            action=command_payload["action"],
            issuer_id=request.issuer_id,
            phase=command_payload["phase"],
            delivered=command.delivered,
        )
        return DeployTodPlanResponse(plan=plan, command=command)

    @router.websocket("/ws/intersections/live")
    async def intersections_live(websocket: WebSocket) -> None:
        await websocket.accept()
        try:
            while True:
                items = database.list_intersections()
                await websocket.send_json(
                    {
                        "type": "snapshot",
                        "count": len(items),
                        "items": [item.model_dump() for item in items],
                    }
                )
                await asyncio.sleep(5)
        except Exception:
            await websocket.close()

    return router
