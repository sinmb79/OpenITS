from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Iterator
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, Integer, JSON, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from openits_server.api.models import (
    CommandAuditEntry,
    DetectorAnalyticsResponse,
    DetectorEventEntry,
    IntersectionSummary,
    PriorityEventEntry,
    SavedTodPlan,
)
from openits_server.catalog import seeded_intersections


class Base(DeclarativeBase):
    """Shared SQLAlchemy declarative base for OpenITS scaffold tables."""


class IntersectionRecord(Base):
    __tablename__ = "intersections"

    intersection_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    controller_mode: Mapped[str] = mapped_column(String(64), nullable=False)
    current_phase: Mapped[str] = mapped_column(String(64), nullable=False)
    detector_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class DetectorEventRecord(Base):
    __tablename__ = "detector_events"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    intersection_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    detector_id: Mapped[str] = mapped_column(String(64), nullable=False)
    occupied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CommandAuditRecord(Base):
    __tablename__ = "command_audit"

    audit_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    intersection_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    issuer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    phase: Mapped[str] = mapped_column(String(64), nullable=False)
    delivered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TodPlanRecord(Base):
    __tablename__ = "tod_plans"

    plan_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    corridor_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    cycle_length: Mapped[int] = mapped_column(Integer, nullable=False)
    hourly_volumes: Mapped[list[int]] = mapped_column(JSON, nullable=False)
    segments: Mapped[list[dict[str, object]]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_deployed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PriorityEventRecord(Base):
    __tablename__ = "priority_events"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    intersection_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    vehicle_id: Mapped[str] = mapped_column(String(128), nullable=False)
    requested_phase: Mapped[str] = mapped_column(String(64), nullable=False)
    route_id: Mapped[str] = mapped_column(String(128), nullable=False)
    priority_strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    command_status: Mapped[str] = mapped_column(String(64), nullable=False)
    issued_by: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


@dataclass(slots=True)
class DatabaseRuntime:
    database_url: str
    engine: object = field(init=False, repr=False)
    session_factory: object = field(init=False, repr=False)

    def __post_init__(self) -> None:
        connect_args = {"check_same_thread": False} if self.database_url.startswith("sqlite") else {}
        self.engine = create_engine(self.database_url, pool_pre_ping=True, connect_args=connect_args)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)

    def bootstrap(self) -> None:
        Base.metadata.create_all(self.engine)

        with self.session() as session:
            if session.scalar(select(IntersectionRecord).limit(1)) is None:
                session.add_all(
                    [
                        IntersectionRecord(**intersection.model_dump())
                        for intersection in seeded_intersections()
                    ]
                )
                session.commit()

    @contextmanager
    def session(self) -> Iterator[Session]:
        session = self.session_factory()
        try:
            yield session
        finally:
            session.close()

    def list_intersections(self) -> list[IntersectionSummary]:
        with self.session() as session:
            rows = session.scalars(
                select(IntersectionRecord).order_by(IntersectionRecord.intersection_id.asc())
            ).all()
            return [
                IntersectionSummary.model_validate(
                    {
                        "intersection_id": row.intersection_id,
                        "name": row.name,
                        "latitude": row.latitude,
                        "longitude": row.longitude,
                        "controller_mode": row.controller_mode,
                        "current_phase": row.current_phase,
                        "detector_count": row.detector_count,
                    }
                )
                for row in rows
            ]

    def upsert_intersection_status(self, payload: dict[str, object]) -> None:
        detectors = payload.get("detectors", []) if isinstance(payload.get("detectors"), list) else []
        detector_count = len(detectors)
        now = datetime.now(timezone.utc)

        with self.session() as session:
            record = session.get(IntersectionRecord, str(payload["intersection_id"]))
            if record is None:
                record = IntersectionRecord(
                    intersection_id=str(payload["intersection_id"]),
                    name=str(payload.get("name") or payload["intersection_id"]),
                    latitude=float(payload.get("latitude", 37.5665)),
                    longitude=float(payload.get("longitude", 126.9780)),
                    controller_mode=str(payload.get("controller_mode", "mock")),
                    current_phase=str(payload.get("current_phase", "UNKNOWN")),
                    detector_count=detector_count,
                )
                session.add(record)
            else:
                record.controller_mode = str(payload.get("controller_mode", record.controller_mode))
                record.current_phase = str(payload.get("current_phase", record.current_phase))
                record.detector_count = detector_count
                if "name" in payload:
                    record.name = str(payload["name"])
                if "latitude" in payload:
                    record.latitude = float(payload["latitude"])
                if "longitude" in payload:
                    record.longitude = float(payload["longitude"])

            for detector in detectors:
                session.add(
                    DetectorEventRecord(
                        intersection_id=str(payload["intersection_id"]),
                        detector_id=str(detector.get("id", "unknown")),
                        occupied=bool(detector.get("occupied", False)),
                        volume=int(detector.get("volume", 0)),
                        observed_at=now,
                    )
                )

            session.commit()

    def list_detector_events(self, intersection_id: str, limit: int = 20) -> list[DetectorEventEntry]:
        with self.session() as session:
            rows = session.scalars(
                select(DetectorEventRecord)
                .where(DetectorEventRecord.intersection_id == intersection_id)
                .order_by(DetectorEventRecord.event_id.desc())
                .limit(limit)
            ).all()
            return [
                DetectorEventEntry(
                    detector_id=row.detector_id,
                    occupied=row.occupied,
                    volume=row.volume,
                    observed_at=row.observed_at,
                )
                for row in rows
            ]

    def get_detector_analytics(
        self,
        intersection_id: str,
        window_minutes: int = 60,
    ) -> DetectorAnalyticsResponse:
        threshold = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
        with self.session() as session:
            rows = session.scalars(
                select(DetectorEventRecord)
                .where(DetectorEventRecord.intersection_id == intersection_id)
                .order_by(DetectorEventRecord.event_id.desc())
            ).all()

        recent_rows = [row for row in rows if self._as_utc(row.observed_at) >= threshold]
        sample_count = len(recent_rows)
        occupied_count = sum(1 for row in recent_rows if row.occupied)
        total_volume = sum(row.volume for row in recent_rows)
        average_volume = total_volume / sample_count if sample_count else 0.0
        peak_volume = max((row.volume for row in recent_rows), default=0)
        occupancy_rate = occupied_count / sample_count if sample_count else 0.0

        return DetectorAnalyticsResponse(
            intersection_id=intersection_id,
            window_minutes=window_minutes,
            sample_count=sample_count,
            occupied_count=occupied_count,
            occupancy_rate=round(occupancy_rate, 3),
            average_volume=round(average_volume, 2),
            peak_volume=peak_volume,
        )

    def record_command_audit(
        self,
        intersection_id: str,
        action: str,
        issuer_id: str,
        phase: str,
        delivered: bool,
    ) -> None:
        with self.session() as session:
            session.add(
                CommandAuditRecord(
                    intersection_id=intersection_id,
                    action=action,
                    issuer_id=issuer_id,
                    phase=phase,
                    delivered=delivered,
                    created_at=datetime.now(timezone.utc),
                )
            )
            session.commit()

    def list_command_audit(self, intersection_id: str, limit: int = 20) -> list[CommandAuditEntry]:
        with self.session() as session:
            rows = session.scalars(
                select(CommandAuditRecord)
                .where(CommandAuditRecord.intersection_id == intersection_id)
                .order_by(CommandAuditRecord.audit_id.desc())
                .limit(limit)
            ).all()
            return [
                CommandAuditEntry(
                    action=row.action,
                    issuer_id=row.issuer_id,
                    phase=row.phase,
                    delivered=row.delivered,
                    created_at=row.created_at,
                )
                for row in rows
            ]

    def save_tod_plan(
        self,
        name: str,
        corridor_id: str,
        cycle_length: int,
        hourly_volumes: list[int],
        segments: list[dict[str, object]],
        created_by: str,
    ) -> SavedTodPlan:
        plan_id = f"TOD-{uuid4().hex[:8].upper()}"
        created_at = datetime.now(timezone.utc)
        with self.session() as session:
            session.add(
                TodPlanRecord(
                    plan_id=plan_id,
                    name=name,
                    corridor_id=corridor_id,
                    status="draft",
                    cycle_length=cycle_length,
                    hourly_volumes=hourly_volumes,
                    segments=segments,
                    created_by=created_by,
                    created_at=created_at,
                    last_deployed_at=None,
                )
            )
            session.commit()
            record = session.get(TodPlanRecord, plan_id)
            assert record is not None
            return self._tod_plan_from_record(record)

    def list_tod_plans(self, limit: int = 20) -> list[SavedTodPlan]:
        with self.session() as session:
            rows = session.scalars(
                select(TodPlanRecord)
                .order_by(TodPlanRecord.created_at.desc())
                .limit(limit)
            ).all()
            return [self._tod_plan_from_record(row) for row in rows]

    def get_tod_plan(self, plan_id: str) -> SavedTodPlan | None:
        with self.session() as session:
            record = session.get(TodPlanRecord, plan_id)
            if record is None:
                return None
            return self._tod_plan_from_record(record)

    def mark_tod_plan_deployed(self, plan_id: str) -> SavedTodPlan:
        with self.session() as session:
            record = session.get(TodPlanRecord, plan_id)
            if record is None:
                raise KeyError(plan_id)
            record.status = "deployed"
            record.last_deployed_at = datetime.now(timezone.utc)
            session.commit()
            session.refresh(record)
            return self._tod_plan_from_record(record)

    def record_priority_event(
        self,
        intersection_id: str,
        vehicle_id: str,
        requested_phase: str,
        route_id: str,
        priority_strategy: str,
        issued_by: str,
        command_status: str,
    ) -> PriorityEventEntry:
        created_at = datetime.now(timezone.utc)
        with self.session() as session:
            session.add(
                PriorityEventRecord(
                    intersection_id=intersection_id,
                    vehicle_id=vehicle_id,
                    requested_phase=requested_phase,
                    route_id=route_id,
                    priority_strategy=priority_strategy,
                    command_status=command_status,
                    issued_by=issued_by,
                    created_at=created_at,
                )
            )
            session.commit()
            row = session.scalars(
                select(PriorityEventRecord)
                .where(PriorityEventRecord.intersection_id == intersection_id)
                .order_by(PriorityEventRecord.event_id.desc())
                .limit(1)
            ).one()
            return self._priority_event_from_record(row)

    def list_priority_events(self, intersection_id: str, limit: int = 20) -> list[PriorityEventEntry]:
        with self.session() as session:
            rows = session.scalars(
                select(PriorityEventRecord)
                .where(PriorityEventRecord.intersection_id == intersection_id)
                .order_by(PriorityEventRecord.event_id.desc())
                .limit(limit)
            ).all()
            return [self._priority_event_from_record(row) for row in rows]

    def _tod_plan_from_record(self, record: TodPlanRecord) -> SavedTodPlan:
        return SavedTodPlan.model_validate(
            {
                "plan_id": record.plan_id,
                "name": record.name,
                "corridor_id": record.corridor_id,
                "status": record.status,
                "cycle_length": record.cycle_length,
                "hourly_volumes": record.hourly_volumes,
                "segments": record.segments,
                "created_by": record.created_by,
                "created_at": record.created_at,
                "last_deployed_at": record.last_deployed_at,
            }
        )

    def _priority_event_from_record(self, row: PriorityEventRecord) -> PriorityEventEntry:
        return PriorityEventEntry(
            vehicle_id=row.vehicle_id,
            requested_phase=row.requested_phase,
            route_id=row.route_id,
            priority_strategy=row.priority_strategy,
            command_status=row.command_status,
            issued_by=row.issued_by,
            created_at=row.created_at,
        )

    def _as_utc(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
