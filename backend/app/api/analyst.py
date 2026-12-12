from datetime import datetime, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents.graph import execute_multi_agent_query
from app.core.config import get_settings
from app.core.database import get_db, get_readonly_db
from app.core.security import ROLE_ANALYST, CurrentContext, get_current_context, require_roles
from app.models import Conversation, Message, SavedQuery
from app.schemas.agents import AnalystQueryRequest, SaveQueryRequest
from app.services.analytics_service import analyze_dataframe_and_build_chart
from app.services.sql_security import get_analyst_schema_description, execute_safe_analyst_sql

router = APIRouter(prefix="/api/analyst", tags=["AI Analyst"])


VERIFIED_SQL_TEMPLATES = {
    "top_products": {
        "title": "Top 5 Selling Products by Revenue",
        "question": "What were our top five selling products?",
        "sql": (
            "SELECT p.name AS product_name, p.sku, SUM(si.quantity) AS units_sold, "
            "ROUND(CAST(SUM(si.line_total) AS NUMERIC), 2) AS total_revenue "
            "FROM sale_items si "
            "JOIN products p ON si.product_id = p.id "
            "WHERE si.organization_id = :org_id AND p.organization_id = :org_id "
            "GROUP BY p.id, p.name, p.sku "
            "ORDER BY total_revenue DESC LIMIT 5"
        ),
    },
    "warehouse_performance": {
        "title": "Sales Performance by Warehouse",
        "question": "Show sales performance by warehouse.",
        "sql": (
            "SELECT w.name AS warehouse_name, COUNT(s.id) AS orders_count, "
            "ROUND(CAST(SUM(s.total_amount) AS NUMERIC), 2) AS total_revenue, "
            "ROUND(CAST(SUM(s.total_amount - s.total_cost) AS NUMERIC), 2) AS gross_profit "
            "FROM sales s "
            "JOIN warehouses w ON s.warehouse_id = w.id "
            "WHERE s.organization_id = :org_id AND w.organization_id = :org_id "
            "GROUP BY w.id, w.name "
            "ORDER BY total_revenue DESC LIMIT 20"
        ),
    },
    "profit_margins": {
        "title": "Highest Profit Margin Products",
        "question": "Which product has the highest profit margin?",
        "sql": (
            "SELECT name AS product_name, sku, purchase_price, selling_price, "
            "ROUND(CAST(((selling_price - purchase_price) / NULLIF(selling_price, 0)) * 100 AS NUMERIC), 1) AS margin_pct "
            "FROM products "
            "WHERE organization_id = :org_id "
            "ORDER BY margin_pct DESC LIMIT 10"
        ),
    },
    "daily_revenue_trend": {
        "title": "Daily Revenue Trend",
        "question": "Show daily revenue trend over recent sales.",
        "sql": (
            "SELECT SUBSTR(CAST(sale_date AS TEXT), 1, 10) AS sale_day, "
            "ROUND(CAST(SUM(total_amount) AS NUMERIC), 2) AS revenue, "
            "ROUND(CAST(SUM(total_cost) AS NUMERIC), 2) AS cost "
            "FROM sales "
            "WHERE organization_id = :org_id "
            "GROUP BY sale_day "
            "ORDER BY sale_day ASC LIMIT 60"
        ),
    },
}


@router.get("/status")
def get_analyst_status(ctx: Annotated[CurrentContext, Depends(get_current_context)]):
    settings = get_settings()
    return {
        "llm_configured": bool(settings.active_ai_provider),
        "active_provider": settings.active_ai_provider,
        "schema_summary": get_analyst_schema_description(),
        "templates": [
            {"key": k, "title": v["title"], "question": v["question"]}
            for k, v in VERIFIED_SQL_TEMPLATES.items()
        ],
    }


@router.get("/conversations")
def list_conversations(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    convs = db.scalars(
        select(Conversation)
        .where(
            Conversation.organization_id == ctx.organization_id,
            Conversation.user_id == ctx.user_id,
        )
        .order_by(desc(Conversation.updated_at))
        .limit(30)
    ).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        }
        for c in convs
    ]


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation(
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_ANALYST, "INVENTORY_MANAGER", "LOGISTICS_MANAGER"))],
    title: str = "New Analysis",
    db: Session = Depends(get_db),
):
    conv = Conversation(
        organization_id=ctx.organization_id,
        user_id=ctx.user_id,
        title=title[:200],
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {"id": conv.id, "title": conv.title, "created_at": conv.created_at}


@router.get("/conversations/{conversation_id}")
def get_conversation_messages(
    conversation_id: str,
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    conv = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.organization_id == ctx.organization_id,
        )
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {
        "id": conv.id,
        "title": conv.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "sql_query": m.sql_query,
                "chart_config": m.chart_config,
                "data_preview": m.data_preview,
                "provenance": m.provenance,
                "execution_steps": m.execution_steps,
                "agent_run_id": m.agent_run_id,
                "created_at": m.created_at,
            }
            for m in conv.messages
        ],
    }


@router.post("/query")
def run_analyst_query(
    payload: AnalystQueryRequest,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_ANALYST, "INVENTORY_MANAGER", "LOGISTICS_MANAGER"))],
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not settings.active_ai_provider:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "LLM_NOT_CONFIGURED",
                "message": "No LLM provider API key is configured. Add GOOGLE_API_KEY or OPENAI_API_KEY to backend .env to run natural-language AI queries, or run verified SQL analytics templates below.",
            },
        )

    conv = None
    if payload.conversation_id:
        conv = db.scalar(
            select(Conversation).where(
                Conversation.id == payload.conversation_id,
                Conversation.organization_id == ctx.organization_id,
            )
        )
    if not conv:
        conv = Conversation(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            title=payload.question[:80],
        )
        db.add(conv)
        db.flush()

    user_msg = Message(
        organization_id=ctx.organization_id,
        conversation_id=conv.id,
        role="user",
        content=payload.question,
    )
    db.add(user_msg)
    conv.updated_at = datetime.now(timezone.utc)
    db.commit()

    result = execute_multi_agent_query(
        db=db,
        organization_id=ctx.organization_id,
        user_id=ctx.user_id,
        question=payload.question,
        thread_id=conv.id,
    )

    if result["status"] == "FAILED":
        assistant_msg = Message(
            organization_id=ctx.organization_id,
            conversation_id=conv.id,
            role="assistant",
            content=f"Analysis could not be completed: {result['error']}",
            sql_query=result.get("sql_query"),
            execution_steps=result.get("execution_steps"),
            agent_run_id=result.get("agent_run_id"),
        )
        db.add(assistant_msg)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "ANALYST_EXECUTION_FAILED",
                "message": result["error"],
                "conversation_id": conv.id,
                "execution_steps": result.get("execution_steps"),
            },
        )

    assistant_msg = Message(
        organization_id=ctx.organization_id,
        conversation_id=conv.id,
        role="assistant",
        content=result["answer"] or "",
        sql_query=result.get("sql_query"),
        chart_config=result.get("chart_config"),
        data_preview=(result.get("rows") or [])[:25],
        provenance=result.get("provenance"),
        execution_steps=result.get("execution_steps"),
        agent_run_id=result.get("agent_run_id"),
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "conversation_id": conv.id,
        "message": {
            "id": assistant_msg.id,
            "role": assistant_msg.role,
            "content": assistant_msg.content,
            "sql_query": assistant_msg.sql_query,
            "chart_config": assistant_msg.chart_config,
            "data_preview": assistant_msg.data_preview,
            "provenance": assistant_msg.provenance,
            "execution_steps": assistant_msg.execution_steps,
            "agent_run_id": assistant_msg.agent_run_id,
            "created_at": assistant_msg.created_at,
        },
        "duration_ms": result["duration_ms"],
    }


@router.post("/templates/{template_key}")
def run_verified_sql_template(
    template_key: str,
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    conversation_id: str | None = None,
    db: Session = Depends(get_db),
):
    tpl = VERIFIED_SQL_TEMPLATES.get(template_key)
    if not tpl:
        raise HTTPException(status_code=404, detail="SQL template not found.")

    ro_gen = get_readonly_db()
    ro_db = next(ro_gen)
    try:
        validated_sql, rows, columns = execute_safe_analyst_sql(ro_db, tpl["sql"], ctx.organization_id)
    finally:
        try:
            next(ro_gen)
        except StopIteration:
            pass

    analysis = analyze_dataframe_and_build_chart(rows, question=tpl["question"])
    summary_text = (
        f"Executed verified SQL analytics query for **{tpl['title']}**. "
        f"Returned {len(rows)} row(s) across columns: {', '.join(columns)}."
    )

    conv = None
    if conversation_id:
        conv = db.scalar(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.organization_id == ctx.organization_id,
            )
        )
    if not conv:
        conv = Conversation(
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            title=tpl["title"],
        )
        db.add(conv)
        db.flush()

    db.add(Message(organization_id=ctx.organization_id, conversation_id=conv.id, role="user", content=tpl["question"]))
    msg = Message(
        organization_id=ctx.organization_id,
        conversation_id=conv.id,
        role="assistant",
        content=summary_text,
        sql_query=validated_sql,
        chart_config=analysis["chart_config"],
        data_preview=rows[:25],
        provenance={"mode": "Verified Read-Only SQL Template + Pandas", "row_count": len(rows)},
        execution_steps=[
            {"step_name": "RETRIEVING DATA", "agent_name": "SQL Executor", "status": "COMPLETED"},
            {"step_name": "ANALYSING RESULTS", "agent_name": "Pandas Engine", "status": "COMPLETED"},
        ],
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    return {
        "conversation_id": conv.id,
        "message": {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "sql_query": msg.sql_query,
            "chart_config": msg.chart_config,
            "data_preview": msg.data_preview,
            "provenance": msg.provenance,
            "execution_steps": msg.execution_steps,
            "created_at": msg.created_at,
        },
    }


@router.get("/saved-queries")
def list_saved_queries(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(SavedQuery)
        .where(SavedQuery.organization_id == ctx.organization_id)
        .order_by(desc(SavedQuery.created_at))
    ).all()
    return [
        {
            "id": q.id,
            "title": q.title,
            "question": q.question,
            "sql_query": q.sql_query,
            "created_at": q.created_at,
        }
        for q in rows
    ]


@router.post("/saved-queries", status_code=status.HTTP_201_CREATED)
def save_query(
    payload: SaveQueryRequest,
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    sq = SavedQuery(
        organization_id=ctx.organization_id,
        user_id=ctx.user_id,
        title=payload.title,
        question=payload.question,
        sql_query=payload.sql_query,
    )
    db.add(sq)
    db.commit()
    db.refresh(sq)
    return {"id": sq.id, "title": sq.title, "question": sq.question, "sql_query": sq.sql_query}
