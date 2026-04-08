"""Phase 0A core tables

Revision ID: 20260408_0001
Revises:
Create Date: 2026-04-08 21:30:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260408_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "intersections",
        sa.Column("intersection_id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("controller_mode", sa.String(length=64), nullable=False),
        sa.Column("current_phase", sa.String(length=64), nullable=False),
        sa.Column("detector_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "detector_events",
        sa.Column("event_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("intersection_id", sa.String(length=64), nullable=False),
        sa.Column("detector_id", sa.String(length=64), nullable=False),
        sa.Column("occupied", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("volume", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_detector_events_intersection_id", "detector_events", ["intersection_id"])
    op.create_table(
        "command_audit",
        sa.Column("audit_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("intersection_id", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("issuer_id", sa.String(length=128), nullable=False),
        sa.Column("phase", sa.String(length=64), nullable=False),
        sa.Column("delivered", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_command_audit_intersection_id", "command_audit", ["intersection_id"])
    op.create_table(
        "tod_plans",
        sa.Column("plan_id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("corridor_id", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="draft"),
        sa.Column("cycle_length", sa.Integer(), nullable=False),
        sa.Column("hourly_volumes", sa.JSON(), nullable=False),
        sa.Column("segments", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_deployed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_tod_plans_corridor_id", "tod_plans", ["corridor_id"])
    op.create_table(
        "priority_events",
        sa.Column("event_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("intersection_id", sa.String(length=64), nullable=False),
        sa.Column("vehicle_id", sa.String(length=128), nullable=False),
        sa.Column("requested_phase", sa.String(length=64), nullable=False),
        sa.Column("route_id", sa.String(length=128), nullable=False),
        sa.Column("priority_strategy", sa.String(length=64), nullable=False),
        sa.Column("command_status", sa.String(length=64), nullable=False),
        sa.Column("issued_by", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_priority_events_intersection_id", "priority_events", ["intersection_id"])


def downgrade() -> None:
    op.drop_index("ix_priority_events_intersection_id", table_name="priority_events")
    op.drop_table("priority_events")
    op.drop_index("ix_tod_plans_corridor_id", table_name="tod_plans")
    op.drop_table("tod_plans")
    op.drop_index("ix_command_audit_intersection_id", table_name="command_audit")
    op.drop_table("command_audit")
    op.drop_index("ix_detector_events_intersection_id", table_name="detector_events")
    op.drop_table("detector_events")
    op.drop_table("intersections")
