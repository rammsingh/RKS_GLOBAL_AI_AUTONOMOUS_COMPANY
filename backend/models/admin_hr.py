"""Admin, HR & Corporate Affairs (ADM) additive SQLAlchemy models."""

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
from backend.models.base import SoftDeleteMixin, TenantMixin, TimestampMixin, new_uuid, utc_now


class AdmCompanyProfile(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "adm_company_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    profile_type: Mapped[str] = mapped_column(
        String(32), default="short", nullable=False
    )  # short, detailed, proposal, email, website, presentation
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    verified_facts_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    agent_code: Mapped[str] = mapped_column(String(32), default="OPS-004", nullable=False)
    created_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class AdmGstReminder(Base, TenantMixin, TimestampMixin):
    __tablename__ = "adm_gst_reminders"
    __table_args__ = (
        UniqueConstraint("tenant_id", "return_type", "filing_period", name="uq_adm_gst_period"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    return_type: Mapped[str] = mapped_column(String(32), nullable=False)  # GSTR-1, GSTR-3B, GSTR-9
    filing_period: Mapped[str] = mapped_column(String(16), nullable=False)  # e.g., 2026-12
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="upcoming", nullable=False, index=True
    )  # upcoming, due_soon, overdue, verified_filed
    supporting_doc_ref: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    escalated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class AdmWhatsappTemplate(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "adm_whatsapp_templates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    audience: Mapped[str] = mapped_column(
        String(32), default="customer", nullable=False
    )  # customer, employee, vendor, partner
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)  # en, hi
    tone: Mapped[str] = mapped_column(
        String(32), default="professional", nullable=False
    )  # professional, polite, follow_up, persuasive
    template_body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="pending_approval", nullable=False, index=True
    )  # draft, pending_approval, approved, rejected
    approval_id: Mapped[str | None] = mapped_column(
        ForeignKey("approvals.id", ondelete="SET NULL"), nullable=True
    )
    is_reusable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AdmOfferLetter(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "adm_offer_letters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    candidate_id: Mapped[str | None] = mapped_column(
        ForeignKey("candidates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    job_opening_id: Mapped[str | None] = mapped_column(
        ForeignKey("job_openings.id", ondelete="SET NULL"), nullable=True
    )
    candidate_name: Mapped[str] = mapped_column(String(160), nullable=False)
    candidate_email: Mapped[str] = mapped_column(String(255), nullable=False)
    designation: Mapped[str] = mapped_column(String(150), nullable=False)
    annual_ctc_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    joining_date: Mapped[str] = mapped_column(String(32), nullable=False)
    employment_terms: Mapped[str] = mapped_column(Text, nullable=False)
    letter_body: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="pending_approval", nullable=False, index=True
    )  # draft, pending_approval, approved, issued, rejected
    approval_id: Mapped[str | None] = mapped_column(
        ForeignKey("approvals.id", ondelete="SET NULL"), nullable=True
    )
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AdmOfferLetterVersion(Base):
    __tablename__ = "adm_offer_letter_versions"
    __table_args__ = (
        UniqueConstraint("offer_letter_id", "version", name="uq_adm_offer_version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    offer_letter_id: Mapped[str] = mapped_column(
        ForeignKey("adm_offer_letters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_by: Mapped[str] = mapped_column(String(64), default="HR-007", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AdmTaskRegistry(Base, TenantMixin, TimestampMixin):
    """Extensible task registry supporting discovered & future Admin/HR tasks."""

    __tablename__ = "adm_task_registry"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_adm_task_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="admin_hr", nullable=False)
    assigned_agent_code: Mapped[str] = mapped_column(String(32), default="HR-001", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="active", nullable=False
    )  # active, pending_discovery, disabled
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
