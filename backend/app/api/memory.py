from typing import Annotated
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ROLE_ANALYST, ROLE_INVENTORY_MANAGER, CurrentContext, get_current_context, require_roles
from app.models import (
    AgentExecutionLog,
    AgentMemory,
    AgentRun,
    BusinessPreference,
    Feedback,
    RecommendationHistory,
)
from app.schemas.agents import (
    FeedbackCreateRequest,
    MemoryCreateRequest,
    MemoryDemoRequest,
    PreferenceCreateRequest,
)
from app.services.memory_service import (
    record_feedback_and_update_memory,
    retrieve_relevant_memories,
    run_memory_improvement_demo,
    store_memory,
    upsert_business_preference,
)

router = APIRouter(prefix="/api", tags=["Agent Memory, Feedback & Activity"])


@router.get("/memory/overview")
def get_memory_overview(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    memory_type: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
):
    org_id = ctx.organization_id

    if q and q.strip():
        memories = retrieve_relevant_memories(
            db,
            org_id,
            query=q.strip(),
            memory_types=[memory_type] if memory_type else None,
            top_k=25,
        )
    else:
        stmt = (
            select(AgentMemory)
            .where(AgentMemory.organization_id == org_id, AgentMemory.is_active.is_(True))
            .order_by(desc(AgentMemory.created_at))
            .limit(40)
        )
        if memory_type:
            stmt = stmt.where(AgentMemory.memory_type == memory_type)
        rows = db.scalars(stmt).all()
        memories = [
            {
                "id": m.id,
                "memory_type": m.memory_type,
                "title": m.title,
                "content": m.content,
                "metadata_json": m.metadata_json,
                "importance_score": m.importance_score,
                "relevance_score": None,
                "created_at": m.created_at,
            }
            for m in rows
        ]

    all_mem_counts = db.scalars(
        select(AgentMemory.memory_type).where(AgentMemory.organization_id == org_id, AgentMemory.is_active.is_(True))
    ).all()
    counts_by_type = {
        "short_term": sum(1 for t in all_mem_counts if t == "short_term"),
        "long_term": sum(1 for t in all_mem_counts if t == "long_term"),
        "episodic": sum(1 for t in all_mem_counts if t == "episodic"),
        "feedback": sum(1 for t in all_mem_counts if t == "feedback"),
    }

    prefs = db.scalars(
        select(BusinessPreference)
        .where(BusinessPreference.organization_id == org_id, BusinessPreference.is_active.is_(True))
        .order_by(desc(BusinessPreference.updated_at))
    ).all()

    recs = db.scalars(
        select(RecommendationHistory)
        .where(RecommendationHistory.organization_id == org_id)
        .order_by(desc(RecommendationHistory.created_at))
        .limit(20)
    ).all()

    fbs = db.scalars(
        select(Feedback)
        .where(Feedback.organization_id == org_id)
        .order_by(desc(Feedback.created_at))
        .limit(20)
    ).all()

    return {
        "total_memories": len(all_mem_counts),
        "counts_by_type": counts_by_type,
        "memories": memories,
        "preferences": [
            {
                "id": p.id,
                "category": p.category,
                "pref_key": p.pref_key,
                "pref_value": p.pref_value,
                "description": p.description,
                "is_active": p.is_active,
                "updated_at": p.updated_at,
            }
            for p in prefs
        ],
        "recommendations": [
            {
                "id": r.id,
                "run_label": r.run_label,
                "domain": r.domain,
                "title": r.title,
                "recommendation_json": r.recommendation_json,
                "assumptions_json": r.assumptions_json,
                "memories_used_json": r.memories_used_json,
                "decision_status": r.decision_status,
                "actual_outcome": r.actual_outcome,
                "created_at": r.created_at,
            }
            for r in recs
        ],
        "feedback_history": [
            {
                "id": f.id,
                "recommendation_id": f.recommendation_id,
                "feedback_type": f.feedback_type,
                "comment": f.comment,
                "extracted_preference_key": f.extracted_preference_key,
                "extracted_preference_value": f.extracted_preference_value,
                "created_at": f.created_at,
            }
            for f in fbs
        ],
    }


@router.post("/memory", status_code=status.HTTP_201_CREATED)
def create_memory(
    payload: MemoryCreateRequest,
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    mem = store_memory(
        db=db,
        organization_id=ctx.organization_id,
        memory_type=payload.memory_type,
        title=payload.title,
        content=payload.content,
        metadata_json=payload.metadata_json,
        importance_score=payload.importance_score,
    )
    return {
        "id": mem.id,
        "memory_type": mem.memory_type,
        "title": mem.title,
        "content": mem.content,
        "created_at": mem.created_at,
    }


@router.get("/memory/search")
def search_memories(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    query: str = Query(min_length=1),
    top_k: int = Query(default=6, ge=1, le=25),
    db: Session = Depends(get_db),
):
    return retrieve_relevant_memories(db, ctx.organization_id, query=query, top_k=top_k)


@router.post("/memory/preferences", status_code=status.HTTP_201_CREATED)
def set_preference(
    payload: PreferenceCreateRequest,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER, ROLE_ANALYST))],
    db: Session = Depends(get_db),
):
    pref = upsert_business_preference(
        db=db,
        organization_id=ctx.organization_id,
        category=payload.category,
        pref_key=payload.pref_key,
        pref_value=payload.pref_value,
        description=payload.description,
    )
    store_memory(
        db=db,
        organization_id=ctx.organization_id,
        memory_type="long_term",
        title=f"Configured Preference: {pref.pref_key} = {pref.pref_value}",
        content=pref.description or f"Business preference {pref.pref_key} set to {pref.pref_value}.",
        metadata_json={"pref_key": pref.pref_key, "pref_value": pref.pref_value},
        importance_score=0.95,
    )
    return {
        "id": pref.id,
        "category": pref.category,
        "pref_key": pref.pref_key,
        "pref_value": pref.pref_value,
        "description": pref.description,
        "updated_at": pref.updated_at,
    }


@router.post("/memory/demo")
def execute_memory_improvement_demo(
    payload: MemoryDemoRequest,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER, ROLE_ANALYST))],
    db: Session = Depends(get_db),
):
    return run_memory_improvement_demo(
        db=db,
        organization_id=ctx.organization_id,
        user_id=ctx.user_id,
        feedback_text=payload.feedback_text,
        safety_stock_days_override=payload.safety_stock_days_override,
    )


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreateRequest,
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    return record_feedback_and_update_memory(
        db=db,
        organization_id=ctx.organization_id,
        user_id=ctx.user_id,
        comment=payload.comment,
        feedback_type=payload.feedback_type,
        recommendation_id=payload.recommendation_id,
    )


@router.get("/agents/runs")
def list_agent_runs(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    runs = db.scalars(
        select(AgentRun)
        .where(AgentRun.organization_id == ctx.organization_id)
        .order_by(desc(AgentRun.created_at))
        .limit(limit)
    ).all()

    result = []
    for r in runs:
        logs = db.scalars(
            select(AgentExecutionLog)
            .where(AgentExecutionLog.agent_run_id == r.id)
            .order_by(AgentExecutionLog.created_at.asc())
        ).all()
        result.append(
            {
                "id": r.id,
                "agent_name": r.agent_name,
                "workflow_type": r.workflow_type,
                "thread_id": r.thread_id,
                "status": r.status,
                "input_summary": r.input_summary,
                "output_summary": r.output_summary,
                "error_message": r.error_message,
                "checkpoint_state": r.checkpoint_state,
                "duration_ms": r.duration_ms,
                "created_at": r.created_at,
                "completed_at": r.completed_at,
                "logs": [
                    {
                        "id": lg.id,
                        "step_name": lg.step_name,
                        "agent_name": lg.agent_name,
                        "status": lg.status,
                        "details_json": lg.details_json,
                        "created_at": lg.created_at,
                    }
                    for lg in logs
                ],
            }
        )
    return result
