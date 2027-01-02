"""Pydantic v2 request and response schemas for RKS AI Automation OS."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field, model_validator


class BootstrapFounderRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=10, max_length=128)
    username: str | None = Field(default=None, min_length=3, max_length=64)


class LoginRequest(BaseModel):
    email: str | None = Field(default=None, max_length=255)
    identifier: str | None = Field(default=None, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def _ensure_identifier(self) -> "LoginRequest":
        ident = (self.identifier or self.email or "").strip()
        if not ident:
            raise ValueError("Provide either User ID (identifier) or email.")
        self.identifier = ident
        return self


class CreateUserRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=10, max_length=128)
    username: str | None = Field(default=None, min_length=3, max_length=64)
    seat_codes: list[str] = Field(default_factory=list)
    org_role: str = Field(default="specialist", max_length=32)
    job_title: str = Field(default="Team Member", max_length=140)
    department_code: str = Field(default="MGT", max_length=16)
    experience_band: str = Field(default="2 yr", max_length=32)
    profile_summary: str = Field(default="", max_length=2000)
    skills: list[str] = Field(default_factory=list)
    allowed_modules: list[str] = Field(default_factory=list)
    must_reset_password: bool = True
    reporting_to_user_id: str | None = None


class ResetPasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


class AdminResetUserPasswordRequest(BaseModel):
    temporary_password: str = Field(min_length=10, max_length=128)
    require_reset_on_login: bool = True


class UpdateOwnProfileRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    job_title: str | None = Field(default=None, min_length=2, max_length=140)
    experience_band: str | None = Field(default=None, max_length=32)
    profile_summary: str | None = Field(default=None, max_length=3000)
    skills: list[str] | None = None


class RoleChangeRequest(BaseModel):
    new_org_role: str = Field(min_length=2, max_length=32)
    new_job_title: str | None = Field(default=None, max_length=140)
    new_department_code: str | None = Field(default=None, max_length=16)
    new_experience_band: str | None = Field(default=None, max_length=32)
    seat_codes: list[str] | None = None
    allowed_modules: list[str] | None = None
    reporting_to_user_id: str | None = None
    reason: str = Field(min_length=3, max_length=500)


class ToggleUserActiveRequest(BaseModel):
    is_active: bool
    reason: str = Field(default="", max_length=500)


class AssignSeatRequest(BaseModel):
    user_id: str
    seat_code: str = Field(pattern=r"^H(0[1-9]|10)$")


class DelegateSeatRequest(BaseModel):
    from_user_id: str
    to_user_id: str
    seat_code: str = Field(pattern=r"^H(0[1-9]|10)$")
    valid_from: datetime
    valid_until: datetime


class CeoObjectiveRequest(BaseModel):
    objective: str = Field(min_length=5, max_length=4000)
    idempotency_key: str | None = Field(default=None, max_length=128)
    execute_now: bool = True


class SalesToQuotationRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=180)
    industry: str = Field(default="Technology", max_length=96)
    country: str = Field(default="India", max_length=64)
    contact_name: str = Field(min_length=2, max_length=150)
    contact_email: EmailStr
    service_code: str = Field(default="SVC-MS-FABRIC", max_length=48)
    estimated_hours: int = Field(default=160, ge=10, le=5000)
    monthly_retainer_inr: float = Field(default=150000.0, ge=0.0, le=5000000.0)
    discount_pct: float = Field(default=0.0, ge=0.0, le=50.0)
    region_code: str | None = Field(default=None, pattern=r"^(IN|AE|US)$")
    currency: str | None = Field(default=None, pattern=r"^(INR|USD|GBP|AED)$")
    tax_id_ref: str = Field(default="", max_length=80)


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(pattern=r"^(approved|rejected)$")
    comment: str = Field(default="", max_length=1000)


class CreateQuotationRequest(BaseModel):
    lead_id: str | None = None
    customer_id: str | None = None
    title: str = Field(min_length=3, max_length=220)
    currency: str = Field(default="INR", pattern=r"^(INR|USD|GBP|AED)$")
    region_code: str | None = Field(default=None, pattern=r"^(IN|AE|US)$")
    tax_id_ref: str = Field(default="", max_length=80)
    estimated_hours: int = Field(default=80, ge=1, le=10000)
    hourly_rate_inr: float = Field(default=3000.0, ge=10.0)
    monthly_recurring_inr: float = Field(default=0.0, ge=0.0)
    discount_pct: float = Field(default=0.0, ge=0.0, le=50.0)
    tax_rate_pct: float = Field(default=18.0, ge=0.0, le=30.0)
    submit_for_approval: bool = True


class EmergencyStopRequest(BaseModel):
    enabled: bool = True
    reason: str = Field(default="", max_length=500)


class BudgetOverrideRequest(BaseModel):
    enabled: bool
    reason: str = Field(min_length=3, max_length=500)


class GenericMessageResponse(BaseModel):
    status: str
    detail: str
    data: dict[str, Any] = Field(default_factory=dict)
