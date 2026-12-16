"""Business domain entities: leads, customers, projects, proposals, campaigns, docs, RAG."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.models.base import (
    EmbeddingVector,
    SoftDeleteMixin,
    TenantMixin,
    TimestampMixin,
    new_uuid,
    utc_now,
)


class BusinessLead(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "business_leads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    company_name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    industry: Mapped[str] = mapped_column(String(96), default="Technology", nullable=False)
    country: Mapped[str] = mapped_column(String(64), default="Global", nullable=False)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    contact_role: Mapped[str | None] = mapped_column(String(120), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[str] = mapped_column(String(64), default="agent_discovery", nullable=False)
    icp_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    qualification_status: Mapped[str] = mapped_column(
        String(32), default="discovered", nullable=False, index=True
    )  # discovered, researched, qualified, outreach_pending, contacted, proposal_sent, won, disqualified
    estimated_value_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    research_notes_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    owner_agent_code: Mapped[str] = mapped_column(String(32), default="SAL-002", nullable=False)


class Customer(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    company_name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    primary_contact: Mapped[str] = mapped_column(String(150), nullable=False)
    billing_email: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str] = mapped_column(String(64), default="India", nullable=False)
    gstin: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)


class Project(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    customer_id: Mapped[str | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    department_code: Mapped[str] = mapped_column(String(16), default="DEV", nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    scope_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False, index=True)
    progress_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    budget_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class Proposal(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "proposals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    lead_id: Mapped[str | None] = mapped_column(
        ForeignKey("business_leads.id", ondelete="SET NULL"), nullable=True, index=True
    )
    customer_id: Mapped[str | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    amount_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="draft", nullable=False, index=True
    )  # draft, pending_approval, approved, sent, accepted, rejected
    approval_id: Mapped[str | None] = mapped_column(
        ForeignKey("approvals.id", ondelete="SET NULL"), nullable=True
    )
    s3_uri: Mapped[str | None] = mapped_column(String(255), nullable=True)


class Campaign(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "campaigns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    channel: Mapped[str] = mapped_column(String(48), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    budget_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    media_studio_project_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    content_draft: Mapped[str] = mapped_column(Text, default="", nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


class Document(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    source_type: Mapped[str] = mapped_column(String(48), default="internal_doc", nullable=False)
    s3_uri: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sha256_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    trust_level: Mapped[str] = mapped_column(
        String(32), default="untrusted_external", nullable=False
    )  # untrusted_external, verified_internal
    classification: Mapped[str] = mapped_column(String(32), default="internal", nullable=False)
    retention_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class KnowledgeChunk(Base, TenantMixin):
    __tablename__ = "knowledge_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVector(384), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
