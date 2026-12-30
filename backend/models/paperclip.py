"""Paperclip-inspired capabilities: Eval Kernel, CLI Harness, Agent Chat, Anchored Review, Tool Gateway."""

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.models.base import TenantMixin, TimestampMixin, new_uuid, utc_now


class AgentEvalSuite(Base, TenantMixin, TimestampMixin):
    """Saved gold test inputs & assertions for verifying agent prompt/skill updates prior to promotion."""

    __tablename__ = "agent_eval_suites"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_eval_suite_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    agent_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    test_cases_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    min_pass_rate_pct: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)
    created_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class AgentEvalRun(Base, TenantMixin):
    """Immutable record of executing an Eval Suite against an AgentVersion."""

    __tablename__ = "agent_eval_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    suite_id: Mapped[str] = mapped_column(
        ForeignKey("agent_eval_suites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    agent_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    passed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pass_rate_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    details_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class CliHarnessJob(Base, TenantMixin, TimestampMixin):
    """Sandboxed CLI Coding Harness & Isolated Git Worktree execution record for DEV agents."""

    __tablename__ = "cli_harness_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    agent_code: Mapped[str] = mapped_column(String(32), default="DEV-005", nullable=False, index=True)
    harness_type: Mapped[str] = mapped_column(
        String(32), default="pytest_verifier", nullable=False
    )  # pytest_verifier, tsc_verifier, git_diff_review, gemini_cli, claude_code, codex
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    branch_name: Mapped[str] = mapped_column(String(120), nullable=False)
    worktree_path: Mapped[str] = mapped_column(String(240), default="isolated-worktree", nullable=False)
    command_profile: Mapped[str] = mapped_column(String(64), default="git_diff_review", nullable=False)
    objective: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False)
    output_excerpt: Mapped[str] = mapped_column(Text, default="", nullable=False)
    tests_passed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    approval_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class AgentChatThread(Base, TenantMixin, TimestampMixin):
    """Persistent 1-on-1 Agent Chat thread with direct Task/Mission hand-off support."""

    __tablename__ = "agent_chat_threads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    agent_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    owner_user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    linked_mission_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    linked_task_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class AgentChatMessage(Base, TenantMixin):
    """Conversation turn inside an AgentChatThread."""

    __tablename__ = "agent_chat_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    thread_id: Mapped[str] = mapped_column(
        ForeignKey("agent_chat_threads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender_type: Mapped[str] = mapped_column(String(16), nullable=False)  # user, agent, system
    sender_id: Mapped[str] = mapped_column(String(64), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class DocumentReviewComment(Base, TenantMixin, TimestampMixin):
    """Anchored inline review feedback on Proposals, Quotations, or Company Profiles."""

    __tablename__ = "document_review_comments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # proposal, quotation, company_profile
    target_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    section_anchor: Mapped[str] = mapped_column(String(120), default="general", nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    author_seat_code: Mapped[str] = mapped_column(String(16), default="H01", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="open", nullable=False)  # open, resolved


class ToolGatewayRule(Base, TenantMixin, TimestampMixin):
    """Granular runtime Tool Gateway policy: allowed | ask_first | off."""

    __tablename__ = "tool_gateway_rules"
    __table_args__ = (UniqueConstraint("tenant_id", "agent_code", "tool_name", name="uq_tool_gateway_rule"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    agent_code: Mapped[str] = mapped_column(String(32), default="*", nullable=False, index=True)
    tool_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    policy: Mapped[str] = mapped_column(String(24), default="allowed", nullable=False)  # allowed, ask_first, off
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    updated_by_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
