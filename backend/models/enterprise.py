"""Enterprise Mission, 4-Layer Company Memory, Skills, 50-Crore Revenue & Delivery Models."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.models.base import SoftDeleteMixin, TenantMixin, TimestampMixin, new_uuid


class MemoryEntry(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Four-layer persistent company memory (L1 Session, L2 Archive, L3 Knowledge, L4 Preferences)."""

    __tablename__ = "memory_entries"
    __table_args__ = (
        UniqueConstraint("tenant_id", "layer", "partition", "content_hash", "version", name="uq_memory_dedup"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    layer: Mapped[str] = mapped_column(
        String(24), nullable=False, index=True
    )  # L1_SESSION, L2_ARCHIVE, L3_KNOWLEDGE, L4_PREFERENCE
    partition: Mapped[str] = mapped_column(
        String(48), default="general", nullable=False, index=True
    )  # mission_context, execution_archive, culture, decisions, learnings, tech_stack, service_catalog, customer_knowledge, founder_preference
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    supersedes_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    mission_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    customer_id: Mapped[str | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    access_scope: Mapped[str] = mapped_column(
        String(32), default="internal", nullable=False
    )  # founder_only, internal, project_scoped
    provenance_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    token_estimate: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retention_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Mission(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Durable multi-stage mission state machine orchestrated by AI CEO (MGT-001)."""

    __tablename__ = "missions"
    __table_args__ = (UniqueConstraint("tenant_id", "mission_code", name="uq_mission_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    mission_code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    parent_task_id: Mapped[str | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    owner_seat_code: Mapped[str] = mapped_column(String(16), default="H01", nullable=False)
    lead_department_code: Mapped[str] = mapped_column(String(16), default="MGT", nullable=False, index=True)
    revenue_engine_code: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    priority: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    budget_inr: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    spent_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="CREATED", nullable=False, index=True
    )  # CREATED, DECOMPOSING, PLANNED, DELEGATED, EXECUTING, REPORTING, REVIEWING, AWAITING_APPROVAL, APPROVED, COMPLETED, REVISION_REQUESTED, PARTIALLY_COMPLETED, SUSPENDED, FAILED, CANCELLED, RECOVERY_AFTER_RESTART
    assigned_agents_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    dependencies_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    execution_plan_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    results_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    checkpoint_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    approval_id: Mapped[str | None] = mapped_column(
        ForeignKey("approvals.id", ondelete="SET NULL"), nullable=True
    )
    revision_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    performance_metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


class MissionStep(Base, TenantMixin, TimestampMixin):
    """Hierarchical CEO -> Dept Leader -> Specialist delegation step & Think-Act-Observe trace."""

    __tablename__ = "mission_steps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    mission_id: Mapped[str] = mapped_column(
        ForeignKey("missions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_index: Mapped[int] = mapped_column(Integer, nullable=False)
    delegation_tier: Mapped[str] = mapped_column(
        String(32), default="specialist", nullable=False
    )  # ceo, department_lead, specialist
    department_code: Mapped[str] = mapped_column(String(16), nullable=False)
    agent_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    task_id: Mapped[str | None] = mapped_column(
        ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True
    )
    depends_on_step_indices_json: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="pending", nullable=False, index=True
    )  # pending, thinking, acting, observing, validating, completed, waiting_approval, failed, cancelled, escalated
    tao_trace_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    max_steps: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    step_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cost_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class SkillDefinition(Base, TenantMixin, TimestampMixin):
    """Reusable permission-controlled enterprise skills across 12 business & technical domains."""

    __tablename__ = "skill_definitions"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_skill_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    domain: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    allowed_departments_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    required_permission_level: Mapped[str] = mapped_column(String(32), default="execute_safe", nullable=False)
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    risk_tier: Mapped[str] = mapped_column(String(24), default="low", nullable=False)
    is_sandboxed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    handler_name: Mapped[str] = mapped_column(String(96), default="deterministic_skill", nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RevenueEngine(Base, TenantMixin, TimestampMixin):
    """Three Revenue Engines powering the INR 50 Crore 12-Month Ambition (+ FitNex incubation)."""

    __tablename__ = "revenue_engines"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_revenue_engine_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # ENG-01, ENG-02, ENG-03
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    annual_target_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    q1_target_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    q2_target_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    q3_target_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    q4_target_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    monthly_target_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    planned_deals_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    planned_avg_deal_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    target_markets_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    department_overlay_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_incubated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    updated_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class RevenueContract(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    """Contracts tracking Bookings vs Recognized Revenue (multi-year cap) vs Cash Collected."""

    __tablename__ = "revenue_contracts"
    __table_args__ = (UniqueConstraint("tenant_id", "contract_number", name="uq_contract_number"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    contract_number: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    revenue_engine_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    department_code: Mapped[str] = mapped_column(String(16), default="SAL", nullable=False, index=True)
    geography: Mapped[str] = mapped_column(String(48), default="India", nullable=False, index=True)
    deal_owner_seat: Mapped[str] = mapped_column(String(16), default="H03", nullable=False)
    lead_id: Mapped[str | None] = mapped_column(
        ForeignKey("business_leads.id", ondelete="SET NULL"), nullable=True
    )
    customer_id: Mapped[str | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    quotation_id: Mapped[str | None] = mapped_column(
        ForeignKey("quotations.id", ondelete="SET NULL"), nullable=True
    )
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    contract_value_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    term_months: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    first_year_recognized_cap_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    recognized_revenue_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cash_collected_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    delivery_cost_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    renewal_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approval_id: Mapped[str | None] = mapped_column(
        ForeignKey("approvals.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(32), default="pending_approval", nullable=False, index=True
    )  # pending_approval, signed, active_delivery, completed, cancelled, renewed
    billing_month: Mapped[str] = mapped_column(String(7), default="2026-12", nullable=False, index=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class DeliveryMilestone(Base, TenantMixin, TimestampMixin):
    """Project milestones, change requests, QA evidence, customer acceptance, and billing."""

    __tablename__ = "delivery_milestones"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    milestone_type: Mapped[str] = mapped_column(String(32), default="delivery", nullable=False)  # delivery, change_request
    owner_seat_code: Mapped[str] = mapped_column(String(16), default="H06", nullable=False)
    assigned_agent_code: Mapped[str] = mapped_column(String(32), default="DEV-001", nullable=False)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    budget_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_cost_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="planned", nullable=False, index=True
    )  # planned, in_progress, qa_review, accepted, billed, blocked
    qa_evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    customer_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    accepted_by: Mapped[str | None] = mapped_column(String(150), nullable=True)
    invoice_id: Mapped[str | None] = mapped_column(
        ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True
    )


class ClientHealthRecord(Base, TenantMixin, TimestampMixin):
    """Customer success health, SLA status, renewals, CSAT, and verified MRR."""

    __tablename__ = "client_health_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    revenue_engine_code: Mapped[str] = mapped_column(String(32), default="ENG-01", nullable=False)
    health_score: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    sla_status: Mapped[str] = mapped_column(String(32), default="green", nullable=False)
    csat_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    active_subscription_mrr_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    next_renewal_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    upsell_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class ExecutionRoadmapItem(Base, TenantMixin, TimestampMixin):
    """30-Day Execution Control Tower milestones (Weeks 1–4) with evidence & dependencies."""

    __tablename__ = "execution_roadmap_items"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_roadmap_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    workstream: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    owner_seat_code: Mapped[str] = mapped_column(String(16), default="H01", nullable=False)
    assigned_agent_code: Mapped[str] = mapped_column(String(32), default="MGT-001", nullable=False)
    due_date: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    dependency_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    evidence_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DealModelAssumption(Base, TenantMixin, TimestampMixin):
    """Configurable planning model assumptions for 50-Crore feasibility (never presented as actuals)."""

    __tablename__ = "deal_model_assumptions"
    __table_args__ = (UniqueConstraint("tenant_id", "engine_code", name="uq_assumption_engine"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    engine_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    target_deals: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    avg_deal_size_inr: Mapped[float] = mapped_column(Float, default=30000000.0, nullable=False)
    win_rate_pct: Mapped[float] = mapped_column(Float, default=20.0, nullable=False)
    lead_to_proposal_pct: Mapped[float] = mapped_column(Float, default=25.0, nullable=False)
    avg_sales_cycle_days: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    expected_gross_margin_pct: Mapped[float] = mapped_column(Float, default=55.0, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="Planning assumption model only", nullable=False)
