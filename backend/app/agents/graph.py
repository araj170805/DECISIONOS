from datetime import datetime, timezone
import json
import time
from typing import Annotated, TypedDict
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.llm_provider import LLMConfigurationError, get_chat_model
from app.core.database import get_readonly_db
from app.models import AgentExecutionLog, AgentRun, BusinessPreference
from app.services.analytics_service import analyze_dataframe_and_build_chart
from app.services.forecasting_service import compute_inventory_forecasts
from app.services.memory_service import retrieve_relevant_memories, store_memory
from app.services.sql_security import (
    SQLValidationError,
    execute_safe_analyst_sql,
    get_analyst_schema_description,
)


class IntentDecision(BaseModel):
    intent: str = Field(description="One of: analyst, inventory, logistics, approval")
    reasoning: str = Field(description="Brief explanation of why this agent was selected")


class SQLPlanOutput(BaseModel):
    query_plan: str = Field(description="Step-by-step analytical plan")
    sql_query: str = Field(description="Single read-only SELECT SQL query filtering by organization_id = :org_id")


class AgentGraphState(TypedDict, total=False):
    organization_id: str
    user_id: str
    question: str
    intent: str
    intent_reasoning: str
    memories: list[dict]
    preferences: list[dict]
    query_plan: str
    sql_query: str
    validated_sql: str
    rows: list[dict]
    columns: list[str]
    analysis: dict
    answer: str
    chart_config: dict | None
    provenance: dict
    execution_steps: list[dict]
    model_provider: str
    error: str | None


def _log_step(state: AgentGraphState, step_name: str, agent_name: str, status: str, details: dict | None = None) -> list[dict]:
    steps = list(state.get("execution_steps") or [])
    steps.append(
        {
            "step_name": step_name,
            "agent_name": agent_name,
            "status": status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "details": details or {},
        }
    )
    return steps


def build_decisionos_graph(db: Session):
    """Builds a coordinated LangGraph multi-agent workflow bound to a DB session."""

    def orchestrator_node(state: AgentGraphState) -> AgentGraphState:
        q = state["question"]
        try:
            llm, model_name = get_chat_model(temperature=0.0)
            structured = llm.with_structured_output(IntentDecision)
            decision = structured.invoke(
                [
                    SystemMessage(
                        content=(
                            "You are the DecisionOS Orchestrator Agent. Classify the business query into one intent: "
                            "'analyst' (revenue, sales, profit, trends, anomalies, product comparisons, SQL analytics), "
                            "'inventory' (stockouts, reorder quantities, safety stock, replenishment), "
                            "'logistics' (delivery routes, warehouses, travel time), or "
                            "'approval' (purchase order approvals)."
                        )
                    ),
                    HumanMessage(content=q),
                ]
            )
            intent = decision.intent if decision.intent in ("analyst", "inventory", "logistics", "approval") else "analyst"
            reasoning = decision.reasoning
        except LLMConfigurationError as exc:
            return {
                "error": str(exc),
                "execution_steps": _log_step(state, "UNDERSTANDING QUERY", "Orchestrator Agent", "FAILED", {"error": str(exc)}),
            }
        except Exception as exc:
            # Fallback keyword routing if structured output fails on a specific model
            ql = q.lower()
            if any(k in ql for k in ("stockout", "reorder", "safety stock", "restock")):
                intent = "inventory"
            elif any(k in ql for k in ("route", "delivery", "dispatch")):
                intent = "logistics"
            else:
                intent = "analyst"
            reasoning = f"Routed via fallback classifier ({exc})"
            model_name = "configured-llm"

        steps = _log_step(
            state,
            "UNDERSTANDING QUERY",
            "Orchestrator Agent",
            "COMPLETED",
            {"intent": intent, "reasoning": reasoning},
        )
        steps = _log_step(
            {"execution_steps": steps},
            "SELECTING AGENT",
            "Orchestrator Agent",
            "COMPLETED",
            {"selected_agent": f"{intent.title()} Agent"},
        )
        return {
            "intent": intent,
            "intent_reasoning": reasoning,
            "model_provider": model_name,
            "execution_steps": steps,
        }

    def memory_retrieve_node(state: AgentGraphState) -> AgentGraphState:
        if state.get("error"):
            return {}
        org_id = state["organization_id"]
        memories = retrieve_relevant_memories(db, org_id, state["question"], top_k=5)
        prefs = db.query(BusinessPreference).filter(
            BusinessPreference.organization_id == org_id,
            BusinessPreference.is_active.is_(True),
        ).all()
        pref_list = [
            {"key": p.pref_key, "value": p.pref_value, "description": p.description}
            for p in prefs
        ]
        steps = _log_step(
            state,
            "RETRIEVING MEMORY",
            "Memory Agent",
            "COMPLETED",
            {"memories_found": len(memories), "active_preferences": len(pref_list)},
        )
        return {"memories": memories, "preferences": pref_list, "execution_steps": steps}

    def analyst_node(state: AgentGraphState) -> AgentGraphState:
        if state.get("error"):
            return {}
        org_id = state["organization_id"]
        question = state["question"]
        schema_doc = get_analyst_schema_description()
        mem_context = json.dumps(
            {"preferences": state.get("preferences", []), "memories": [m["title"] + ": " + m["content"] for m in state.get("memories", [])]},
            default=str,
        )

        try:
            llm, model_name = get_chat_model(temperature=0.0)
            sql_gen = llm.with_structured_output(SQLPlanOutput)
            plan_res = sql_gen.invoke(
                [
                    SystemMessage(
                        content=(
                            "You are the DecisionOS Data Analyst Agent. Generate a single, safe, read-only SQL SELECT query.\n"
                            "STRICT RULES:\n"
                            "1. ONLY output a SELECT (or WITH ... SELECT) query.\n"
                            "2. NEVER use INSERT, UPDATE, DELETE, DROP, ALTER, or comments.\n"
                            "3. EVERY queried table MUST filter by `organization_id = :org_id` (use the literal named parameter `:org_id`).\n"
                            "4. Support PostgreSQL and SQLite compatible SQL: cast floating-point expressions to NUMERIC before ROUND, e.g. `ROUND(CAST(SUM(total_amount) AS NUMERIC), 2)`, and for dates use `SUBSTR(CAST(sale_date AS TEXT), 1, 10)`.\n"
                            "5. Include LIMIT <= 500.\n\n"
                            f"SCHEMA:\n{schema_doc}\n"
                            f"MEMORY CONTEXT:\n{mem_context}"
                        )
                    ),
                    HumanMessage(content=question),
                ]
            )
        except LLMConfigurationError as exc:
            return {
                "error": str(exc),
                "execution_steps": _log_step(state, "RETRIEVING DATA", "Data Analyst Agent", "FAILED", {"error": str(exc)}),
            }
        except Exception as exc:
            return {
                "error": f"Failed to generate SQL plan: {exc}",
                "execution_steps": _log_step(state, "RETRIEVING DATA", "Data Analyst Agent", "FAILED", {"error": str(exc)}),
            }

        # Execute SQL in read-only session
        ro_gen = get_readonly_db()
        ro_db = next(ro_gen)
        try:
            validated_sql, rows, columns = execute_safe_analyst_sql(ro_db, plan_res.sql_query, org_id)
        except SQLValidationError as exc:
            return {
                "query_plan": plan_res.query_plan,
                "sql_query": plan_res.sql_query,
                "error": f"SQL Security Validator blocked query: {exc}",
                "execution_steps": _log_step(state, "RETRIEVING DATA", "Data Analyst Agent", "FAILED", {"error": str(exc)}),
            }
        except Exception as exc:
            return {
                "query_plan": plan_res.query_plan,
                "sql_query": plan_res.sql_query,
                "error": f"SQL execution error: {exc}",
                "execution_steps": _log_step(state, "RETRIEVING DATA", "Data Analyst Agent", "FAILED", {"error": str(exc)}),
            }
        finally:
            try:
                next(ro_gen)
            except StopIteration:
                pass

        steps = _log_step(
            state,
            "RETRIEVING DATA",
            "Data Analyst Agent",
            "COMPLETED",
            {"rows_returned": len(rows), "columns": columns},
        )

        # Pandas analysis & chart selection
        analysis = analyze_dataframe_and_build_chart(rows, question=question)
        steps = _log_step(
            {"execution_steps": steps},
            "ANALYSING RESULTS",
            "Data Analyst Agent",
            "COMPLETED",
            {"chart_type": analysis["chart_config"]["type"], "anomalies": len(analysis["anomalies"])},
        )

        # Generate clear NL explanation strictly grounded in retrieved rows & Pandas stats
        try:
            narrative_resp = llm.invoke(
                [
                    SystemMessage(
                        content=(
                            "You are the DecisionOS Data Analyst Agent. Explain the query findings clearly and concisely "
                            "for a business executive. Cite ONLY numbers present in the data and statistics below. "
                            "Do not invent figures. Highlight key drivers, anomalies if any, and actionable next steps."
                        )
                    ),
                    HumanMessage(
                        content=(
                            f"Question: {question}\n"
                            f"Query Plan: {plan_res.query_plan}\n"
                            f"Rows Returned ({len(rows)}): {json.dumps(rows[:25], default=str)}\n"
                            f"Pandas Summary Stats: {json.dumps(analysis['summary_stats'], default=str)}\n"
                            f"Detected Anomalies: {json.dumps(analysis['anomalies'], default=str)}\n"
                            f"Relevant Memories: {mem_context}"
                        )
                    ),
                ]
            )
            answer = narrative_resp.content if isinstance(narrative_resp.content, str) else str(narrative_resp.content)
        except Exception as exc:
            answer = f"Query returned {len(rows)} record(s). Summary statistics: {json.dumps(analysis['summary_stats'])} (Narrative note: {exc})"

        steps = _log_step(
            {"execution_steps": steps},
            "GENERATING INSIGHTS",
            "Data Analyst Agent",
            "COMPLETED",
            {"model": model_name},
        )

        return {
            "query_plan": plan_res.query_plan,
            "sql_query": plan_res.sql_query,
            "validated_sql": validated_sql,
            "rows": rows,
            "columns": columns,
            "analysis": analysis,
            "chart_config": analysis["chart_config"],
            "answer": answer,
            "provenance": {
                "tables_queried": [t for t in ("products", "sales", "sale_items", "inventory", "warehouses", "orders", "purchase_orders", "suppliers", "customers") if t in validated_sql.lower()],
                "row_count": len(rows),
                "model_provider": model_name,
                "memories_applied": len(state.get("memories", [])),
                "preferences_applied": state.get("preferences", []),
            },
            "execution_steps": steps,
        }

    def inventory_node(state: AgentGraphState) -> AgentGraphState:
        if state.get("error"):
            return {}
        org_id = state["organization_id"]
        forecasts = compute_inventory_forecasts(db, org_id)
        at_risk = [f for f in forecasts if f["risk_level"] in ("Critical", "High")]
        steps = _log_step(
            state,
            "RETRIEVING DATA",
            "Inventory Agent",
            "COMPLETED",
            {"products_analyzed": len(forecasts), "at_risk": len(at_risk)},
        )
        chart_data = [
            {
                "product": f["product_name"][:22],
                "current_stock": f["current_stock"],
                "recommended_reorder": f["recommended_reorder_qty"],
                "safety_stock": f["safety_stock_units"],
            }
            for f in forecasts[:8]
        ]
        chart_config = {
            "type": "bar",
            "title": "Stock vs Recommended Reorder & Safety Buffer",
            "x_key": "product",
            "y_keys": ["current_stock", "recommended_reorder", "safety_stock"],
            "data": chart_data,
        }
        steps = _log_step(
            {"execution_steps": steps},
            "ANALYSING RESULTS",
            "Inventory Agent",
            "COMPLETED",
            {"safety_stock_days": forecasts[0]["safety_stock_days"] if forecasts else 5},
        )

        try:
            llm, model_name = get_chat_model(temperature=0.1)
            resp = llm.invoke(
                [
                    SystemMessage(
                        content="You are the DecisionOS Inventory Intelligence Agent. Summarize stockout risks and replenishment recommendations concisely using ONLY the computed forecast data."
                    ),
                    HumanMessage(
                        content=(
                            f"Question: {state['question']}\n"
                            f"Active Preferences: {json.dumps(state.get('preferences', []))}\n"
                            f"Top Forecasts: {json.dumps(forecasts[:8], default=str)}"
                        )
                    ),
                ]
            )
            answer = resp.content if isinstance(resp.content, str) else str(resp.content)
        except Exception:
            answer = (
                f"Analyzed {len(forecasts)} SKUs using {forecasts[0]['safety_stock_days'] if forecasts else 5}-day safety stock policy. "
                f"{len(at_risk)} SKU(s) are at Critical or High stockout risk."
            )
            model_name = "deterministic-forecast-engine"

        steps = _log_step(
            {"execution_steps": steps},
            "GENERATING INSIGHTS",
            "Inventory Agent",
            "COMPLETED",
            {"model": model_name},
        )
        return {
            "rows": forecasts[:12],
            "columns": ["sku", "product_name", "current_stock", "forecast_daily_demand", "risk_level", "recommended_reorder_qty"],
            "chart_config": chart_config,
            "answer": answer,
            "provenance": {
                "tables_queried": ["products", "inventory", "sales", "sale_items", "business_preferences"],
                "row_count": len(forecasts),
                "model_provider": model_name,
                "memories_applied": len(state.get("memories", [])),
                "preferences_applied": state.get("preferences", []),
            },
            "execution_steps": steps,
        }

    def memory_store_node(state: AgentGraphState) -> AgentGraphState:
        if state.get("error"):
            return {}
        org_id = state["organization_id"]
        store_memory(
            db=db,
            organization_id=org_id,
            memory_type="episodic",
            title=f"Analyst Query: {state['question'][:120]}",
            content=(state.get("answer") or "")[:800],
            metadata_json={"intent": state.get("intent"), "sql": state.get("validated_sql", "")},
            importance_score=0.65,
        )
        steps = _log_step(
            state,
            "UPDATING MEMORY",
            "Memory Agent",
            "COMPLETED",
            {"stored_type": "episodic"},
        )
        return {"execution_steps": steps}

    def route_by_intent(state: AgentGraphState) -> str:
        if state.get("error"):
            return "memory_store"
        if state.get("intent") == "inventory":
            return "inventory"
        return "analyst"

    builder = StateGraph(AgentGraphState)
    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("memory_retrieve", memory_retrieve_node)
    builder.add_node("analyst", analyst_node)
    builder.add_node("inventory", inventory_node)
    builder.add_node("memory_store", memory_store_node)

    builder.add_edge(START, "orchestrator")
    builder.add_edge("orchestrator", "memory_retrieve")
    builder.add_conditional_edges(
        "memory_retrieve",
        route_by_intent,
        {
            "analyst": "analyst",
            "inventory": "inventory",
            "memory_store": "memory_store",
        },
    )
    builder.add_edge("analyst", "memory_store")
    builder.add_edge("inventory", "memory_store")
    builder.add_edge("memory_store", END)

    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)


def execute_multi_agent_query(
    db: Session,
    organization_id: str,
    user_id: str,
    question: str,
    thread_id: str,
) -> dict:
    started = time.perf_counter()
    run = AgentRun(
        organization_id=organization_id,
        user_id=user_id,
        agent_name="Orchestrator Agent",
        workflow_type="MULTI_AGENT_GRAPH",
        thread_id=thread_id,
        status="RUNNING",
        input_summary=question[:500],
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    graph = build_decisionos_graph(db)
    final_state = graph.invoke(
        {
            "organization_id": organization_id,
            "user_id": user_id,
            "question": question,
            "execution_steps": [],
        },
        config={"configurable": {"thread_id": thread_id}},
    )

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    steps = final_state.get("execution_steps") or []
    for step in steps:
        db.add(
            AgentExecutionLog(
                organization_id=organization_id,
                agent_run_id=run.id,
                step_name=step["step_name"],
                agent_name=step["agent_name"],
                status=step["status"],
                details_json=step.get("details", {}),
            )
        )

    if final_state.get("error"):
        run.status = "FAILED"
        run.error_message = final_state["error"]
        run.output_summary = final_state["error"][:500]
    else:
        run.status = "COMPLETED"
        run.output_summary = (final_state.get("answer") or "")[:500]

    run.duration_ms = elapsed_ms
    run.completed_at = datetime.now(timezone.utc)
    run.checkpoint_state = {
        "thread_id": thread_id,
        "intent": final_state.get("intent"),
        "validated_sql": final_state.get("validated_sql"),
        "steps_count": len(steps),
    }
    db.commit()

    return {
        "agent_run_id": run.id,
        "status": run.status,
        "error": final_state.get("error"),
        "intent": final_state.get("intent"),
        "query_plan": final_state.get("query_plan"),
        "sql_query": final_state.get("validated_sql") or final_state.get("sql_query"),
        "answer": final_state.get("answer"),
        "chart_config": final_state.get("chart_config"),
        "rows": final_state.get("rows", []),
        "columns": final_state.get("columns", []),
        "provenance": final_state.get("provenance", {}),
        "execution_steps": steps,
        "duration_ms": elapsed_ms,
    }
