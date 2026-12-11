from datetime import datetime, timezone
from typing import Annotated
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ROLE_INVENTORY_MANAGER, CurrentContext, get_current_context, require_roles
from app.models import (
    AgentRun,
    ApprovalHistory,
    ApprovalRequest,
    Organization,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    Supplier,
    Warehouse,
)
from app.schemas.agents import RestockDraftRequest
from app.schemas.business import ForecastItemOut
from app.services.forecasting_service import compute_inventory_forecasts, get_active_safety_stock_days

router = APIRouter(prefix="/api/forecast", tags=["Forecasting & Stockout Risk"])


@router.get("/stockouts", response_model=list[ForecastItemOut])
def get_stockout_forecasts(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    safety_stock_days: int | None = Query(default=None, ge=1, le=90),
    db: Session = Depends(get_db),
):
    return compute_inventory_forecasts(
        db, ctx.organization_id, safety_stock_days_override=safety_stock_days
    )


@router.post("/draft-po", status_code=status.HTTP_201_CREATED)
def draft_purchase_order_from_forecast(
    payload: RestockDraftRequest,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    forecasts = compute_inventory_forecasts(db, ctx.organization_id)
    safety_days = get_active_safety_stock_days(db, ctx.organization_id)
    candidates = [
        f
        for f in forecasts
        if f["risk_level"] in payload.include_risk_levels and f["recommended_reorder_qty"] > 0
    ]
    if payload.supplier_id:
        candidates = [c for c in candidates if c["supplier_id"] == payload.supplier_id]

    if not candidates:
        raise HTTPException(
            status_code=400,
            detail="No products match the selected stockout risk levels for replenishment.",
        )

    # Group by primary supplier (pick top risk supplier if unspecified)
    target_supplier_id = payload.supplier_id or candidates[0]["supplier_id"]
    if not target_supplier_id:
        sup = db.scalar(select(Supplier).where(Supplier.organization_id == ctx.organization_id))
        if not sup:
            raise HTTPException(status_code=400, detail="No supplier assigned to at-risk products.")
        target_supplier_id = sup.id

    supplier_items = [c for c in candidates if c["supplier_id"] == target_supplier_id] or candidates
    org = db.scalar(select(Organization).where(Organization.id == ctx.organization_id))
    wh = (
        db.scalar(select(Warehouse).where(Warehouse.id == payload.warehouse_id, Warehouse.organization_id == ctx.organization_id))
        if payload.warehouse_id
        else db.scalar(select(Warehouse).where(Warehouse.organization_id == ctx.organization_id))
    )

    subtotal = round(sum(i["recommended_reorder_qty"] * i["unit_cost"] for i in supplier_items), 2)
    tax_rate = org.tax_rate if org else 0.08
    tax_amount = round(subtotal * tax_rate, 2)
    total_amount = round(subtotal + tax_amount, 2)

    po_number = f"PO-AI-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{str(uuid.uuid4())[:4].upper()}"
    rationale = (
        f"Drafted by Inventory Agent using {safety_days}-day safety stock policy. "
        f"Includes {len(supplier_items)} SKU(s) classified as {', '.join(payload.include_risk_levels)} risk. "
        f"Human approval is required before dispatching to supplier."
    )

    po = PurchaseOrder(
        organization_id=ctx.organization_id,
        po_number=po_number,
        supplier_id=target_supplier_id,
        warehouse_id=wh.id if wh else None,
        created_by=ctx.user_id,
        status="Pending Approval",
        subtotal=subtotal,
        tax_rate=tax_rate,
        tax_amount=tax_amount,
        total_amount=total_amount,
        ai_generated=True,
        ai_rationale=rationale,
        notes="Generated from Demand Forecasting & Stockout Risk Engine.",
        is_demo=False,
    )
    db.add(po)
    db.flush()

    for item in supplier_items:
        db.add(
            PurchaseOrderItem(
                organization_id=ctx.organization_id,
                purchase_order_id=po.id,
                product_id=item["product_id"],
                quantity=item["recommended_reorder_qty"],
                unit_cost=item["unit_cost"],
                line_total=round(item["recommended_reorder_qty"] * item["unit_cost"], 2),
                is_demo=False,
            )
        )

    run = AgentRun(
        organization_id=ctx.organization_id,
        user_id=ctx.user_id,
        agent_name="Approval Agent",
        workflow_type="PO_DRAFT_FOR_APPROVAL",
        status="AWAITING_APPROVAL",
        input_summary=f"Draft replenishment PO for risk levels: {payload.include_risk_levels}",
        output_summary=f"Created {po_number} (${total_amount:,.2f}) pending human approval.",
        completed_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    ap_req = ApprovalRequest(
        organization_id=ctx.organization_id,
        entity_type="PURCHASE_ORDER",
        entity_id=po.id,
        requested_by=ctx.user_id,
        agent_run_id=run.id,
        status="PENDING",
        summary=f"Approve AI-drafted {po_number} (${total_amount:,.2f})",
        payload_snapshot={"po_number": po_number, "items": len(supplier_items), "safety_stock_days": safety_days},
    )
    db.add(ap_req)
    db.flush()
    db.add(
        ApprovalHistory(
            organization_id=ctx.organization_id,
            approval_request_id=ap_req.id,
            actor_user_id=ctx.user_id,
            action="SUBMITTED",
            comment=rationale,
        )
    )
    db.commit()

    return {
        "purchase_order_id": po.id,
        "po_number": po.po_number,
        "status": po.status,
        "total_amount": po.total_amount,
        "items_count": len(supplier_items),
        "safety_stock_days_used": safety_days,
        "approval_request_id": ap_req.id,
    }
