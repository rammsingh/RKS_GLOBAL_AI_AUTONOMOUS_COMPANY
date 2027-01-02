"""Central AI CEO (MGT-001) stateful orchestrator built on LangGraph."""

from datetime import datetime, timezone
import re
from typing import Any, TypedDict
import uuid

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.budgeting.service import get_budget_status
from backend.models.governance import AuditLog
from backend.models.identity import Department, SystemSetting
from backend.models.orchestration import (
    AgentMessage,
    AgentRun,
    Task,
    TaskAssignment,
    TaskDependency,
)
from backend.models.workforce import Agent, AgentVersion
from backend.orchestration.memory_service import retrieve_mission_context
from backend.orchestration.queue_engine import execute_run_with_retry
from backend.routing.model_router import RoutingRequest, route_and_execute
from backend.security.prompt_defense import detect_prompt_injection, isolate_untrusted_content


class CeoPlanState(TypedDict, total=False):
    tenant_id: str
    objective: str
    idempotency_key: str
    requested_by_user_id: str | None
    category: str
    department_code: str
    intelligence_level: str
    planned_agent_codes: list[str]
    parent_task_id: str
    child_task_ids: list[str]
    status: str
    summary: str
    blocked_reason: str | None


def _classify_node(state: CeoPlanState) -> CeoPlanState:
    text = (state.get("objective") or "").lower()
    if any(k in text for k in ["lead", "sales", "quote", "quotation", "proposal", "prospect"]):
        return {
            **state,
            "category": "sales_to_quotation",
            "department_code": "SAL",
            "intelligence_level": "standard",
            "planned_agent_codes": ["SAL-002", "SAL-003", "SAL-006", "SAL-007", "SAL-011"],
        }
    if any(k in text for k in ["support", "ticket", "whatsapp", "customer query"]):
        return {
            **state,
            "category": "customer_support",
            "department_code": "SUP",
            "intelligence_level": "standard",
            "planned_agent_codes": ["SUP-005", "SUP-002", "SUP-006"],
        }
    if re.search(
        r"\b(?:fabric|power bi|sql|etl|data|ssrs|databricks|adf|pyspark|migration|warehouse|erp|hrms)\b",
        text,
    ):
        return {
            **state,
            "category": "data_bi",
            "department_code": "DAT",
            "intelligence_level": "reasoning",
            "planned_agent_codes": ["DAT-001", "DAT-004", "DAT-005"],
        }
    if re.search(
        r"\b(?:code|api|app|application|deploy|deployment|software|bug|saas|portal|multi-tenant|chatbot|rag|n8n|agentic|genai)\b",
        text,
    ):
        return {
            **state,
            "category": "software_dev",
            "department_code": "DEV",
            "intelligence_level": "coding",
            "planned_agent_codes": ["DEV-001", "DEV-003", "DEV-002"],
        }
    if any(k in text for k in ["invoice", "gst", "expense", "finance", "payment"]):
        return {
            **state,
            "category": "finance",
            "department_code": "FIN",
            "intelligence_level": "deterministic",
            "planned_agent_codes": ["FIN-001", "FIN-002", "FIN-006"],
        }
    return {
        **state,
        "category": "management_strategy",
        "department_code": "MGT",
        "intelligence_level": "standard",
        "planned_agent_codes": ["MGT-002", "MGT-003"],
    }


def _build_planner_graph():
    builder = StateGraph(CeoPlanState)
    builder.add_node("classify_objective", _classify_node)
    builder.add_edge(START, "classify_objective")
    builder.add_edge("classify_objective", END)
    return builder.compile()


_PLANNER_GRAPH = _build_planner_graph()


async def orchestrate_objective(
    db: AsyncSession,
    tenant_id: str,
    objective: str,
    requested_by_user_id: str | None = None,
    idempotency_key: str | None = None,
    execute_now: bool = True,
) -> dict[str, Any]:
    """AI CEO (MGT-001) plans, checks governance/budget, assigns tasks, and runs bounded steps."""
    idem = idempotency_key or f"ceo-{uuid.uuid4().hex[:16]}"
    existing = await db.scalar(
        select(Task).where(Task.tenant_id == tenant_id, Task.idempotency_key == idem)
    )
    if existing:
        return {
            "idempotent_replay": True,
            "parent_task_id": existing.id,
            "status": existing.status,
            "result": existing.result_json,
        }

    # Check global kill switch & budget posture
    kill_setting = await db.scalar(
        select(SystemSetting).where(
            SystemSetting.tenant_id == tenant_id, SystemSetting.key == "global_kill_switch"
        )
    )
    if kill_setting and (kill_setting.value_json or {}).get("enabled"):
        raise RuntimeError("Global emergency stop is active; AI CEO cannot dispatch new objectives.")

    budget = await get_budget_status(db, tenant_id)
    if budget.emergency_stop_active:
        raise RuntimeError("Budget emergency stop is active.")

    # Run LangGraph classification & planning graph
    plan: CeoPlanState = _PLANNER_GRAPH.invoke(
        {
            "tenant_id": tenant_id,
            "objective": objective,
            "idempotency_key": idem,
            "requested_by_user_id": requested_by_user_id,
        }
    )

    dept = await db.scalar(
        select(Department).where(
            Department.tenant_id == tenant_id, Department.code == plan["department_code"]
        )
    )
    if dept and dept.is_paused:
        raise RuntimeError(f"Department {dept.code} is paused by emergency control.")

    ceo_agent = await db.scalar(
        select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == "MGT-001")
    )
    if not ceo_agent:
        raise RuntimeError("AI CEO (MGT-001) is not seeded in database.")

    injections = detect_prompt_injection(objective)
    safe_objective = isolate_untrusted_content(objective, source="ceo_objective")
    mem_ctx = await retrieve_mission_context(db, tenant_id, objective)
    mem_banner = "\n".join(f"[{m['layer']}] {m['summary']}" for m in mem_ctx["entries"])
    contextual_payload = f"{mem_banner}\n\n{safe_objective}" if mem_banner else safe_objective

    parent_task = Task(
        tenant_id=tenant_id,
        idempotency_key=idem,
        department_id=dept.id if dept else None,
        requested_by_user_id=requested_by_user_id,
        orchestrator_thread_id=f"thread-{uuid.uuid4().hex[:12]}",
        title=objective[:160],
        objective=objective,
        category=plan["category"],
        priority=3,
        status="running" if execute_now else "queued",
        intelligence_level=plan["intelligence_level"],
        complexity="medium",
        payload_json={
            "planned_agents": plan["planned_agent_codes"],
            "injection_signals": injections,
        },
    )
    db.add(parent_task)
    await db.flush()

    child_ids: list[str] = []
    prev_task_id: str | None = None
    outputs: list[dict[str, Any]] = []

    for idx, agent_code in enumerate(plan["planned_agent_codes"], start=1):
        agent = await db.scalar(
            select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == agent_code)
        )
        if not agent or not agent.is_active or agent.is_paused:
            continue

        child = Task(
            tenant_id=tenant_id,
            idempotency_key=f"{idem}-step-{idx}-{agent_code}",
            parent_task_id=parent_task.id,
            department_id=agent.department_id,
            requested_by_user_id=requested_by_user_id,
            orchestrator_thread_id=parent_task.orchestrator_thread_id,
            title=f"[{agent_code}] Step {idx}: {objective[:100]}",
            objective=objective,
            category=plan["category"],
            priority=4,
            status="queued",
            intelligence_level="deterministic" if agent.model_preference == "deterministic" else "standard",
            complexity="low" if agent.model_preference == "deterministic" else "medium",
            max_token_budget=1500,
            max_cost_inr=10.0,
        )
        db.add(child)
        await db.flush()
        child_ids.append(child.id)

        if prev_task_id:
            db.add(TaskDependency(task_id=child.id, depends_on_task_id=prev_task_id))
        db.add(TaskAssignment(tenant_id=tenant_id, task_id=child.id, agent_id=agent.id))
        db.add(
            AgentMessage(
                tenant_id=tenant_id,
                task_id=child.id,
                from_agent_id=ceo_agent.id,
                to_agent_id=agent.id,
                message_type="task_assignment",
                payload_json={"step": idx, "objective": objective[:200]},
                correlation_id=parent_task.orchestrator_thread_id,
            )
        )

        if execute_now:
            version = await db.scalar(
                select(AgentVersion).where(
                    AgentVersion.agent_id == agent.id, AgentVersion.is_current.is_(True)
                )
            )
            run = AgentRun(
                tenant_id=tenant_id,
                task_id=child.id,
                agent_id=agent.id,
                agent_version_id=version.id if version else None,
                status="queued",
                checkpoint_id=f"ckpt-{uuid.uuid4().hex[:12]}",
                worker_id="ceo-inline-worker",
                input_payload_json={"objective": objective, "step": idx},
            )
            db.add(run)
            await db.flush()

            async def _step_exec(
                _agent=agent, _version=version, _run=run, _child=child
            ) -> dict[str, Any]:
                res = await route_and_execute(
                    db=db,
                    tenant_id=tenant_id,
                    req=RoutingRequest(
                        objective=_child.title,
                        system_instructions=(
                            _version.system_instructions if _version else f"You are {_agent.agent_code}"
                        ),
                        user_payload=contextual_payload,
                        intelligence_level=_child.intelligence_level,
                        complexity=_child.complexity,
                        max_token_budget=_child.max_token_budget,
                        max_cost_inr=_child.max_cost_inr,
                        agent_id=_agent.id,
                        department_id=_agent.department_id,
                        agent_run_id=_run.id,
                    ),
                )
                return {
                    "status": "completed",
                    "agent_code": _agent.agent_code,
                    "provider": res.provider_code,
                    "model": res.model_name,
                    "cost_inr": res.actual_cost_inr,
                    "summary": res.output_text,
                }

            completed_run = await execute_run_with_retry(db, run, agent, child, _step_exec)
            outputs.append(completed_run.output_payload_json)
        prev_task_id = child.id

    parent_task.status = "completed" if execute_now else "queued"
    parent_task.result_json = {
        "category": plan["category"],
        "department_code": plan["department_code"],
        "child_task_ids": child_ids,
        "step_outputs": outputs,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="agent",
            actor_id="MGT-001",
            action="ceo_objective_orchestrated",
            resource_type="task",
            resource_id=parent_task.id,
            metadata_json={"category": plan["category"], "child_count": len(child_ids)},
        )
    )
    await db.commit()
    return {
        "idempotent_replay": False,
        "parent_task_id": parent_task.id,
        "department_code": plan["department_code"],
        "category": plan["category"],
        "child_task_ids": child_ids,
        "status": parent_task.status,
        "result": parent_task.result_json,
    }
