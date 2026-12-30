"""Paperclip Capabilities API: Atomic Checkout, Eval Kernel, CLI Harness, Agent Chat, Review & Tool Gateway."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import get_db
from backend.integrations.cli_harness import approve_and_merge_cli_worktree, run_cli_harness_job
from backend.models.paperclip import (
    AgentChatMessage,
    AgentChatThread,
    AgentEvalRun,
    AgentEvalSuite,
    CliHarnessJob,
    DocumentReviewComment,
    ToolGatewayRule,
)
from backend.models.workforce import Agent
from backend.orchestration.paperclip_service import (
    atomic_checkout_task,
    coalesced_wakeup,
    handoff_chat_to_mission,
    promote_agent_version_with_eval,
    release_task_checkout,
    rollback_agent_version,
    run_agent_eval_suite,
    send_agent_chat_message,
)
from backend.security.rbac import AuthenticatedPrincipal, require_permission, require_seats

router = APIRouter(prefix="/api/v1/paperclip", tags=["Paperclip Capabilities"])


class CheckoutRequest(BaseModel):
    worker_id: str = Field(..., min_length=2, max_length=64)
    ttl_seconds: int = Field(default=120, ge=15, le=3600)


class ReleaseCheckoutRequest(BaseModel):
    checkout_run_id: str
    final_status: str = Field(default="completed", pattern="^(completed|queued|failed|cancelled)$")


class CoalescedWakeupRequest(BaseModel):
    agent_code: str = Field(default="SAL-002", min_length=3, max_length=32)
    coalesce_key: str = Field(..., min_length=3, max_length=128)
    objective: str = Field(..., min_length=5, max_length=2000)
    is_private: bool = False
    allowed_seat_codes: list[str] = Field(default_factory=list)


class EvalSuiteCreate(BaseModel):
    code: str = Field(..., min_length=3, max_length=48)
    agent_code: str = Field(..., min_length=3, max_length=32)
    name: str = Field(..., min_length=3, max_length=180)
    min_pass_rate_pct: float = Field(default=100.0, ge=1.0, le=100.0)
    test_cases: list[dict] = Field(default_factory=list, min_length=1)


class PromoteVersionRequest(BaseModel):
    new_instructions: str = Field(..., min_length=15, max_length=10000)
    suite_id: str


class RollbackVersionRequest(BaseModel):
    target_version: int = Field(..., ge=1)


class CliHarnessRunRequest(BaseModel):
    agent_code: str = Field(default="DEV-005", min_length=3, max_length=32)
    harness_type: str = Field(
        default="git_diff_review",
        pattern="^(git_diff_review|pytest_verifier|tsc_verifier|gemini_cli|claude_code|codex)$",
    )
    branch_name: str = Field(default="feature/rks-dev-task", min_length=2, max_length=120)
    objective: str = Field(..., min_length=5, max_length=1000)
    project_id: str | None = None


class ChatCreateRequest(BaseModel):
    agent_code: str = Field(default="MGT-001", min_length=3, max_length=32)
    title: str = Field(..., min_length=3, max_length=200)
    is_private: bool = False


class ChatSendRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=4000)


class ReviewCommentCreate(BaseModel):
    target_type: str = Field(..., pattern="^(proposal|quotation|company_profile)$")
    target_id: str
    section_anchor: str = Field(default="general", min_length=2, max_length=120)
    comment: str = Field(..., min_length=3, max_length=2000)


class ToolGatewayUpsert(BaseModel):
    agent_code: str = Field(default="*", min_length=1, max_length=32)
    tool_name: str = Field(..., min_length=2, max_length=100)
    policy: str = Field(..., pattern="^(allowed|ask_first|off)$")
    notes: str = Field(default="", max_length=500)


# --- 1. Atomic Task Checkout & Coalescing ---
@router.post("/tasks/{task_id}/checkout")
async def checkout_task_endpoint(
    task_id: str,
    body: CheckoutRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await atomic_checkout_task(db, principal.tenant_id, task_id, body.worker_id, body.ttl_seconds)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/tasks/{task_id}/release")
async def release_task_endpoint(
    task_id: str,
    body: ReleaseCheckoutRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        t = await release_task_checkout(db, principal.tenant_id, task_id, body.checkout_run_id, body.final_status)
        return {"task_id": t.id, "status": t.status}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/wakeups/coalesce")
async def coalesce_wakeup_endpoint(
    body: CoalescedWakeupRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    return await coalesced_wakeup(
        db=db,
        tenant_id=principal.tenant_id,
        agent_code=body.agent_code,
        coalesce_key=body.coalesce_key,
        objective=body.objective,
        is_private=body.is_private,
        allowed_seat_codes=body.allowed_seat_codes,
    )


# --- 2. Eval Kernel & Safe Version Promotion ---
@router.get("/evals/suites")
async def list_eval_suites(
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    suites = (
        await db.scalars(
            select(AgentEvalSuite).where(AgentEvalSuite.tenant_id == principal.tenant_id).order_by(AgentEvalSuite.code)
        )
    ).all()
    runs = (
        await db.scalars(
            select(AgentEvalRun)
            .where(AgentEvalRun.tenant_id == principal.tenant_id)
            .order_by(AgentEvalRun.created_at.desc())
            .limit(40)
        )
    ).all()
    return {
        "suites": [
            {
                "id": s.id,
                "code": s.code,
                "agent_code": s.agent_code,
                "name": s.name,
                "min_pass_rate_pct": s.min_pass_rate_pct,
                "case_count": len(s.test_cases_json or []),
            }
            for s in suites
        ],
        "recent_runs": [
            {
                "id": r.id,
                "suite_id": r.suite_id,
                "agent_code": r.agent_code,
                "agent_version": r.agent_version,
                "pass_rate_pct": r.pass_rate_pct,
                "passed": r.passed,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ],
    }


@router.post("/evals/suites", status_code=status.HTTP_201_CREATED)
async def create_eval_suite(
    body: EvalSuiteCreate,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    if await db.scalar(select(AgentEvalSuite).where(AgentEvalSuite.tenant_id == principal.tenant_id, AgentEvalSuite.code == body.code.upper())):
        raise HTTPException(status_code=409, detail="Eval suite code already exists")
    ag = await db.scalar(select(Agent).where(Agent.tenant_id == principal.tenant_id, Agent.agent_code == body.agent_code.upper()))
    if not ag:
        raise HTTPException(status_code=404, detail="Agent not found")
    s = AgentEvalSuite(
        tenant_id=principal.tenant_id,
        code=body.code.upper(),
        agent_code=ag.agent_code,
        name=body.name,
        test_cases_json=body.test_cases,
        min_pass_rate_pct=body.min_pass_rate_pct,
        created_by_user_id=principal.user_id,
    )
    db.add(s)
    await db.commit()
    return {"id": s.id, "code": s.code, "agent_code": s.agent_code}


@router.post("/evals/suites/{suite_id}/run")
async def run_eval_suite_endpoint(
    suite_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        r = await run_agent_eval_suite(db, principal.tenant_id, suite_id)
        return {
            "id": r.id,
            "agent_code": r.agent_code,
            "agent_version": r.agent_version,
            "passed_count": r.passed_count,
            "total_count": r.total_count,
            "pass_rate_pct": r.pass_rate_pct,
            "passed": r.passed,
            "details": r.details_json,
        }
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/evals/agents/{agent_code}/promote")
async def promote_agent_after_eval_endpoint(
    agent_code: str,
    body: PromoteVersionRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await promote_agent_version_with_eval(
            db, principal.tenant_id, agent_code, body.new_instructions, body.suite_id, principal.user_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/evals/agents/{agent_code}/rollback")
async def rollback_agent_version_endpoint(
    agent_code: str,
    body: RollbackVersionRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await rollback_agent_version(db, principal.tenant_id, agent_code, body.target_version, principal.user_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# --- 3. Sandboxed CLI Coding Harness & Isolated Git Worktrees ---
@router.get("/cli-harness")
async def list_cli_harness_jobs(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    jobs = (
        await db.scalars(
            select(CliHarnessJob)
            .where(CliHarnessJob.tenant_id == principal.tenant_id)
            .order_by(CliHarnessJob.created_at.desc())
            .limit(40)
        )
    ).all()
    return {
        "jobs": [
            {
                "id": j.id,
                "agent_code": j.agent_code,
                "harness_type": j.harness_type,
                "branch_name": j.branch_name,
                "worktree_path": j.worktree_path,
                "objective": j.objective,
                "status": j.status,
                "output_excerpt": j.output_excerpt,
                "tests_passed": j.tests_passed,
                "approval_id": j.approval_id,
            }
            for j in jobs
        ]
    }


@router.post("/cli-harness/run", status_code=status.HTTP_201_CREATED)
async def trigger_cli_harness(
    body: CliHarnessRunRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        j = await run_cli_harness_job(
            db, principal.tenant_id, body.agent_code, body.harness_type, body.branch_name, body.objective, body.project_id
        )
        return {
            "id": j.id,
            "branch_name": j.branch_name,
            "worktree_path": j.worktree_path,
            "status": j.status,
            "output_excerpt": j.output_excerpt,
            "approval_id": j.approval_id,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/cli-harness/{job_id}/merge-approved")
async def merge_cli_worktree_endpoint(
    job_id: str,
    approval_id: str,
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01", "H06"])),
    db: AsyncSession = Depends(get_db),
):
    try:
        j = await approve_and_merge_cli_worktree(db, principal.tenant_id, job_id, approval_id, principal.user_id)
        return {"id": j.id, "branch_name": j.branch_name, "status": j.status}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# --- 4. Interactive Agent Chat + Anchored Document Reviews ---
@router.get("/chats")
async def list_chat_threads(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(AgentChatThread)
            .where(AgentChatThread.tenant_id == principal.tenant_id)
            .order_by(AgentChatThread.created_at.desc())
            .limit(40)
        )
    ).all()
    visible = [
        t
        for t in rows
        if not t.is_private or principal.is_founder or t.owner_user_id == principal.user_id
    ]
    return {
        "threads": [
            {
                "id": t.id,
                "agent_code": t.agent_code,
                "title": t.title,
                "linked_mission_id": t.linked_mission_id,
                "is_private": t.is_private,
            }
            for t in visible
        ]
    }


@router.post("/chats", status_code=status.HTTP_201_CREATED)
async def create_chat_thread(
    body: ChatCreateRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    ag = await db.scalar(select(Agent).where(Agent.tenant_id == principal.tenant_id, Agent.agent_code == body.agent_code.upper()))
    if not ag:
        raise HTTPException(status_code=404, detail="Agent not found")
    t = AgentChatThread(
        tenant_id=principal.tenant_id,
        agent_code=ag.agent_code,
        title=body.title,
        owner_user_id=principal.user_id,
        is_private=body.is_private,
    )
    db.add(t)
    await db.commit()
    return {"id": t.id, "agent_code": t.agent_code, "title": t.title}


@router.get("/chats/{thread_id}/messages")
async def get_chat_messages(
    thread_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    t = await db.scalar(select(AgentChatThread).where(AgentChatThread.tenant_id == principal.tenant_id, AgentChatThread.id == thread_id))
    if not t:
        raise HTTPException(status_code=404, detail="Thread not found")
    if t.is_private and not principal.is_founder and t.owner_user_id != principal.user_id:
        raise HTTPException(status_code=403, detail="Private thread restricted")
    msgs = (
        await db.scalars(
            select(AgentChatMessage).where(AgentChatMessage.thread_id == thread_id).order_by(AgentChatMessage.created_at)
        )
    ).all()
    return {
        "messages": [
            {"id": m.id, "sender_type": m.sender_type, "sender_id": m.sender_id, "body": m.body, "created_at": m.created_at.isoformat()}
            for m in msgs
        ]
    }


@router.post("/chats/{thread_id}/messages")
async def post_chat_message(
    thread_id: str,
    body: ChatSendRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await send_agent_chat_message(
            db, principal.tenant_id, thread_id, principal.user_id, body.message, is_founder=principal.is_founder
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/chats/{thread_id}/handoff")
async def handoff_chat_endpoint(
    thread_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        seat = principal.seats[0] if principal.seats else "H01"
        return await handoff_chat_to_mission(db, principal.tenant_id, thread_id, owner_seat_code=seat)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/reviews")
async def list_review_comments(
    target_type: str | None = Query(default=None),
    target_id: str | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(DocumentReviewComment).where(DocumentReviewComment.tenant_id == principal.tenant_id)
    if target_type:
        stmt = stmt.where(DocumentReviewComment.target_type == target_type)
    if target_id:
        stmt = stmt.where(DocumentReviewComment.target_id == target_id)
    rows = (await db.scalars(stmt.order_by(DocumentReviewComment.created_at.desc()).limit(60))).all()
    return {
        "comments": [
            {
                "id": c.id,
                "target_type": c.target_type,
                "target_id": c.target_id,
                "section_anchor": c.section_anchor,
                "comment": c.comment,
                "author_seat_code": c.author_seat_code,
                "status": c.status,
            }
            for c in rows
        ]
    }


@router.post("/reviews", status_code=status.HTTP_201_CREATED)
async def add_review_comment(
    body: ReviewCommentCreate,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    c = DocumentReviewComment(
        tenant_id=principal.tenant_id,
        target_type=body.target_type,
        target_id=body.target_id,
        section_anchor=body.section_anchor,
        comment=body.comment,
        author_seat_code=principal.seats[0] if principal.seats else "H01",
    )
    db.add(c)
    await db.commit()
    return {"id": c.id, "section_anchor": c.section_anchor, "status": c.status}


@router.post("/reviews/{comment_id}/resolve")
async def resolve_review_comment(
    comment_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    c = await db.scalar(
        select(DocumentReviewComment).where(
            DocumentReviewComment.tenant_id == principal.tenant_id, DocumentReviewComment.id == comment_id
        )
    )
    if not c:
        raise HTTPException(status_code=404, detail="Comment not found")
    c.status = "resolved"
    await db.commit()
    return {"id": c.id, "status": c.status}


# --- 5. Granular Tool Gateway Policies (Allowed / Ask First / Off) ---
@router.get("/tool-gateway")
async def list_tool_gateway_rules(
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(ToolGatewayRule)
            .where(ToolGatewayRule.tenant_id == principal.tenant_id)
            .order_by(ToolGatewayRule.agent_code, ToolGatewayRule.tool_name)
        )
    ).all()
    return {
        "rules": [
            {"id": r.id, "agent_code": r.agent_code, "tool_name": r.tool_name, "policy": r.policy, "notes": r.notes}
            for r in rows
        ]
    }


@router.put("/tool-gateway")
async def upsert_tool_gateway_rule(
    body: ToolGatewayUpsert,
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01", "H02", "H05"])),
    db: AsyncSession = Depends(get_db),
):
    ag_code = body.agent_code.upper() if body.agent_code != "*" else "*"
    rule = await db.scalar(
        select(ToolGatewayRule).where(
            ToolGatewayRule.tenant_id == principal.tenant_id,
            ToolGatewayRule.agent_code == ag_code,
            ToolGatewayRule.tool_name == body.tool_name,
        )
    )
    if rule:
        rule.policy = body.policy
        rule.notes = body.notes
        rule.updated_by_user_id = principal.user_id
    else:
        rule = ToolGatewayRule(
            tenant_id=principal.tenant_id,
            agent_code=ag_code,
            tool_name=body.tool_name,
            policy=body.policy,
            notes=body.notes,
            updated_by_user_id=principal.user_id,
        )
        db.add(rule)
    await db.commit()
    return {"id": rule.id, "agent_code": rule.agent_code, "tool_name": rule.tool_name, "policy": rule.policy}
