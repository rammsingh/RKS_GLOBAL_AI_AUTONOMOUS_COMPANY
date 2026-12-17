"""Phase 2 commercial, RKS AI products, OPC compliance, and non-AI expense models."""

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


class ServiceCatalogItem(Base, TenantMixin, TimestampMixin):
    __tablename__ = "service_catalog_items"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_service_catalog_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    vertical: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    delivery_model: Mapped[str] = mapped_column(String(48), default="fixed_price", nullable=False)
    default_currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    base_price_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


class RateCard(Base, TenantMixin, TimestampMixin):
    __tablename__ = "rate_cards"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_rate_card_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    role_title: Mapped[str] = mapped_column(String(120), nullable=False)
    vertical: Mapped[str] = mapped_column(String(64), nullable=False)
    hourly_rate_inr: Mapped[float] = mapped_column(Float, default=2500.0, nullable=False)
    hourly_rate_usd: Mapped[float] = mapped_column(Float, default=35.0, nullable=False)
    monthly_retainer_inr: Mapped[float] = mapped_column(Float, default=150000.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Quotation(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "quotations"
    __table_args__ = (UniqueConstraint("tenant_id", "quote_number", name="uq_quotation_number"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    quote_number: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    lead_id: Mapped[str | None] = mapped_column(
        ForeignKey("business_leads.id", ondelete="SET NULL"), nullable=True, index=True
    )
    customer_id: Mapped[str | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    proposal_id: Mapped[str | None] = mapped_column(
        ForeignKey("proposals.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    one_time_fee_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    monthly_recurring_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_rate_pct: Mapped[float] = mapped_column(Float, default=18.0, nullable=False)
    tax_amount_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="draft", nullable=False, index=True
    )  # draft, pending_approval, approved, sent, accepted, rejected
    approval_id: Mapped[str | None] = mapped_column(
        ForeignKey("approvals.id", ondelete="SET NULL"), nullable=True
    )
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    line_items_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)


class QuotationVersion(Base):
    __tablename__ = "quotation_versions"
    __table_args__ = (UniqueConstraint("quotation_id", "version", name="uq_quotation_version"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    quotation_id: Mapped[str] = mapped_column(
        ForeignKey("quotations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    pdf_s3_uri: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[str] = mapped_column(String(64), default="SAL-011", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class Product(Base, TenantMixin, TimestampMixin):
    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_product_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    integration_mode: Mapped[str] = mapped_column(String(48), default="internal_module", nullable=False)
    pricing_model: Mapped[str] = mapped_column(String(64), default="saas_subscription", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    roadmap_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    boundary_schema: Mapped[str] = mapped_column(String(64), default="logical_tenant_product_id", nullable=False)


class CorporateComplianceItem(Base, TenantMixin, TimestampMixin):
    """Separate legal-approval workflow items for OPC feasibility & statutory compliance."""

    __tablename__ = "corporate_compliance_items"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_compliance_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    workstream: Mapped[str] = mapped_column(String(48), default="opc_conversion", nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    authority: Mapped[str] = mapped_column(String(96), default="MCA / CA-CS", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="pending_legal_review", nullable=False, index=True
    )
    requires_founder_signoff: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class Expense(Base, TenantMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "expenses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    billing_month: Mapped[str] = mapped_column(String(7), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    vendor_name: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    amount_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="recorded", nullable=False)
