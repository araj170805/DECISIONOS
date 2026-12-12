from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import CurrentContext, get_current_context
from app.models import (
    AgentRun,
    ApprovalRequest,
    Inventory,
    Order,
    Organization,
    Product,
    PurchaseOrder,
    Sale,
    SaleItem,
    Warehouse,
)
from app.services.forecasting_service import compute_inventory_forecasts

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


def _resolve_date_range(
    range_key: str,
    start_date: str | None,
    end_date: str | None,
) -> tuple[datetime, datetime]:
    now = datetime.now(timezone.utc)
    if range_key == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return start, now
    if range_key == "7d":
        return now - timedelta(days=7), now
    if range_key == "90d":
        return now - timedelta(days=90), now
    if range_key == "custom" and start_date and end_date:
        try:
            s = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            e = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            if s.tzinfo is None:
                s = s.replace(tzinfo=timezone.utc)
            if e.tzinfo is None:
                e = e.replace(tzinfo=timezone.utc)
            return s, e.replace(hour=23, minute=59, second=59)
        except ValueError:
            pass
    return now - timedelta(days=30), now


@router.get("/overview")
def get_dashboard_overview(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    range: str = Query(default="30d", pattern="^(today|7d|30d|90d|custom)$"),
    start_date: str | None = None,
    end_date: str | None = None,
    warehouse_id: str | None = None,
    db: Session = Depends(get_db),
):
    org_id = ctx.organization_id
    org = db.scalar(select(Organization).where(Organization.id == org_id))
    dt_start, dt_end = _resolve_date_range(range, start_date, end_date)
    warehouses = db.scalars(select(Warehouse).where(Warehouse.organization_id == org_id)).all()

    # 1. Revenue & Sales metrics in selected date range
    sales_stmt = select(Sale).where(
        Sale.organization_id == org_id,
        Sale.sale_date >= dt_start,
        Sale.sale_date <= dt_end,
    )
    if warehouse_id:
        sales_stmt = sales_stmt.where(Sale.warehouse_id == warehouse_id)
    sales_rows = db.scalars(sales_stmt.order_by(Sale.sale_date.asc())).all()

    total_revenue = round(sum(s.total_amount for s in sales_rows), 2)
    total_cost = round(sum(s.total_cost for s in sales_rows), 2)
    gross_margin_pct = round(((total_revenue - total_cost) / total_revenue * 100), 1) if total_revenue > 0 else 0.0

    # Previous period comparison
    period_len = max((dt_end - dt_start).total_seconds(), 86400)
    prev_start = dt_start - timedelta(seconds=period_len)
    prev_revenue = float(
        db.scalar(
            select(func.coalesce(func.sum(Sale.total_amount), 0.0)).where(
                Sale.organization_id == org_id,
                Sale.sale_date >= prev_start,
                Sale.sale_date < dt_start,
            )
        )
        or 0.0
    )
    revenue_delta_pct = (
        round(((total_revenue - prev_revenue) / prev_revenue) * 100, 1)
        if prev_revenue > 0
        else 0.0
    )

    # 2. Orders count in period + recent orders
    order_count_stmt = select(func.count(Order.id)).where(
        Order.organization_id == org_id,
        Order.order_date >= dt_start,
        Order.order_date <= dt_end,
    )
    if warehouse_id:
        order_count_stmt = order_count_stmt.where(Order.warehouse_id == warehouse_id)
    total_orders = int(db.scalar(order_count_stmt) or 0)
    recent_orders_stmt = select(Order).where(Order.organization_id == org_id)
    if warehouse_id:
        recent_orders_stmt = recent_orders_stmt.where(Order.warehouse_id == warehouse_id)
    recent_orders = db.scalars(
        recent_orders_stmt.order_by(desc(Order.order_date)).limit(6)
    ).all()

    # 3. Inventory Value & Health breakdown
    inv_stmt = (
        select(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .where(Inventory.organization_id == org_id)
    )
    if warehouse_id:
        inv_stmt = inv_stmt.where(Inventory.warehouse_id == warehouse_id)
    inv_rows = db.execute(inv_stmt).all()

    total_inventory_value = 0.0
    healthy_count = 0
    low_stock_count = 0
    out_of_stock_count = 0
    overstocked_count = 0

    warehouse_health: dict[str, dict] = {}
    for inv, prod, wh in inv_rows:
        val = inv.quantity_on_hand * prod.purchase_price
        total_inventory_value += val
        if inv.quantity_on_hand <= 0:
            out_of_stock_count += 1
            bucket = "out_of_stock"
        elif inv.quantity_on_hand <= prod.reorder_level:
            low_stock_count += 1
            bucket = "low_stock"
        elif inv.quantity_on_hand > inv.max_stock_level:
            overstocked_count += 1
            bucket = "overstocked"
        else:
            healthy_count += 1
            bucket = "healthy"

        wh_entry = warehouse_health.setdefault(
            wh.name,
            {"warehouse": wh.name, "healthy": 0, "low_stock": 0, "out_of_stock": 0, "overstocked": 0, "value": 0.0},
        )
        wh_entry[bucket] += 1
        wh_entry["value"] = round(wh_entry["value"] + val, 2)

    # 4. Stockout Risk Forecast
    forecasts = compute_inventory_forecasts(db, org_id)
    at_risk_items = [f for f in forecasts if f["risk_level"] in ("Critical", "High")]

    # 5. Pending Purchase Orders & Approvals
    pending_pos = db.scalars(
        select(PurchaseOrder)
        .where(
            PurchaseOrder.organization_id == org_id,
            PurchaseOrder.status.in_(["Draft", "Pending Approval"]),
        )
        .order_by(desc(PurchaseOrder.created_at))
    ).all()
    pending_approvals_count = int(
        db.scalar(
            select(func.count(ApprovalRequest.id)).where(
                ApprovalRequest.organization_id == org_id,
                ApprovalRequest.status == "PENDING",
            )
        )
        or 0
    )

    # 6. Sales Performance daily series
    daily_map: dict[str, dict] = {}
    for sale in sales_rows:
        day_key = sale.sale_date.strftime("%Y-%m-%d")
        entry = daily_map.setdefault(day_key, {"date": day_key, "revenue": 0.0, "cost": 0.0, "sales_count": 0})
        entry["revenue"] = round(entry["revenue"] + sale.total_amount, 2)
        entry["cost"] = round(entry["cost"] + sale.total_cost, 2)
        entry["sales_count"] += 1
    sales_chart = list(daily_map.values())

    # 7. Recent AI activities
    recent_runs = db.scalars(
        select(AgentRun)
        .where(AgentRun.organization_id == org_id)
        .order_by(desc(AgentRun.created_at))
        .limit(6)
    ).all()

    # 8. Data-driven business insights computed from actual DB state
    insights: list[dict] = []
    if at_risk_items:
        top_risk = at_risk_items[0]
        insights.append(
            {
                "id": "risk-top",
                "severity": "danger" if top_risk["risk_level"] == "Critical" else "warning",
                "title": f"Stockout Risk: {top_risk['product_name']}",
                "detail": top_risk["explanation"],
                "action_href": "/inventory",
                "action_label": "Inspect Inventory",
            }
        )
    if pending_approvals_count > 0:
        insights.append(
            {
                "id": "pending-po",
                "severity": "info",
                "title": f"{pending_approvals_count} Purchase Order(s) awaiting human approval",
                "detail": "AI-generated replenishment drafts require explicit manager sign-off before sending to suppliers.",
                "action_href": "/orders",
                "action_label": "Review Approvals",
            }
        )
    if total_revenue > 0:
        top_prod_row = db.execute(
            select(Product.name, func.sum(SaleItem.line_total).label("rev"))
            .join(SaleItem, SaleItem.product_id == Product.id)
            .join(Sale, SaleItem.sale_id == Sale.id)
            .where(
                Sale.organization_id == org_id,
                Sale.sale_date >= dt_start,
                Sale.sale_date <= dt_end,
            )
            .group_by(Product.id, Product.name)
            .order_by(desc("rev"))
            .limit(1)
        ).first()
        if top_prod_row:
            insights.append(
                {
                    "id": "top-seller",
                    "severity": "success",
                    "title": f"Top Revenue Driver: {top_prod_row[0]}",
                    "detail": f"Generated ${float(top_prod_row[1]):,.2f} in the selected window ({gross_margin_pct}% overall gross margin).",
                    "action_href": "/analyst",
                    "action_label": "Ask AI Analyst",
                }
            )
    if overstocked_count > 0:
        insights.append(
            {
                "id": "overstock",
                "severity": "warning",
                "title": f"{overstocked_count} Overstocked SKU(s) tying up working capital",
                "detail": "Stock levels exceed configured maximum thresholds. Consider promotional pricing or warehouse rebalancing.",
                "action_href": "/inventory",
                "action_label": "View Overstock",
            }
        )

    return {
        "is_demo_environment": bool(org and org.has_demo_data),
        "organization_name": org.name if org else "",
        "currency": org.currency if org else "USD",
        "warehouses": [{"id": w.id, "name": w.name, "code": w.code} for w in warehouses],
        "date_range": {
            "key": range,
            "start": dt_start.isoformat(),
            "end": dt_end.isoformat(),
        },
        "kpis": {
            "total_revenue": total_revenue,
            "revenue_delta_pct": revenue_delta_pct,
            "gross_margin_pct": gross_margin_pct,
            "total_orders": total_orders,
            "total_sales_transactions": len(sales_rows),
            "total_inventory_value": round(total_inventory_value, 2),
            "total_products": len(inv_rows),
            "products_at_stockout_risk": len(at_risk_items),
            "pending_purchase_orders": len(pending_pos),
            "pending_approvals": pending_approvals_count,
        },
        "sales_performance_chart": sales_chart,
        "inventory_health_summary": [
            {"status": "Healthy", "count": healthy_count, "color": "#16A34A"},
            {"status": "Low Stock", "count": low_stock_count, "color": "#D97706"},
            {"status": "Out of Stock", "count": out_of_stock_count, "color": "#DC2626"},
            {"status": "Overstocked", "count": overstocked_count, "color": "#4F46E5"},
        ],
        "warehouse_health": list(warehouse_health.values()),
        "stockout_risk_items": at_risk_items[:6],
        "recent_orders": [
            {
                "id": o.id,
                "order_number": o.order_number,
                "status": o.status,
                "delivery_address": o.delivery_address,
                "total_amount": o.total_amount,
                "order_date": o.order_date,
                "is_demo": o.is_demo,
            }
            for o in recent_orders
        ],
        "pending_pos": [
            {
                "id": po.id,
                "po_number": po.po_number,
                "status": po.status,
                "total_amount": po.total_amount,
                "ai_generated": po.ai_generated,
                "created_at": po.created_at,
                "is_demo": po.is_demo,
            }
            for po in pending_pos[:5]
        ],
        "recent_ai_activities": [
            {
                "id": r.id,
                "agent_name": r.agent_name,
                "workflow_type": r.workflow_type,
                "status": r.status,
                "input_summary": r.input_summary,
                "output_summary": r.output_summary,
                "duration_ms": r.duration_ms,
                "created_at": r.created_at,
            }
            for r in recent_runs
        ],
        "insights": insights,
    }
