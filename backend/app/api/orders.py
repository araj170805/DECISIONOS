from datetime import datetime, timezone
from typing import Annotated
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    ROLE_APPROVER,
    ROLE_INVENTORY_MANAGER,
    CurrentContext,
    get_current_context,
    require_roles,
)
from app.models import (
    ApprovalHistory,
    ApprovalRequest,
    Inventory,
    InventoryMovement,
    Organization,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    Supplier,
    User,
    Warehouse,
)
from app.schemas.operations import (
    ApprovalHistoryOut,
    POItemOut,
    PurchaseOrderCreate,
    PurchaseOrderDecision,
    PurchaseOrderOut,
)
from app.services.memory_service import store_memory

router = APIRouter(prefix="/api", tags=["Purchase Orders & Approvals"])


def _po_to_out(db: Session, po: PurchaseOrder) -> PurchaseOrderOut:
    sup = db.scalar(select(Supplier).where(Supplier.id == po.supplier_id)) if po.supplier_id else None
    wh = db.scalar(select(Warehouse).where(Warehouse.id == po.warehouse_id)) if po.warehouse_id else None

    items_out: list[POItemOut] = []
    for item in po.items:
        prod = db.scalar(select(Product).where(Product.id == item.product_id))
        items_out.append(
            POItemOut(
                id=item.id,
                product_id=item.product_id,
                product_name=prod.name if prod else "Product",
                sku=prod.sku if prod else "",
                quantity=item.quantity,
                unit_cost=item.unit_cost,
                line_total=item.line_total,
            )
        )

    ap_req = db.scalar(
        select(ApprovalRequest)
        .where(
            ApprovalRequest.organization_id == po.organization_id,
            ApprovalRequest.entity_id == po.id,
            ApprovalRequest.entity_type == "PURCHASE_ORDER",
        )
        .order_by(desc(ApprovalRequest.created_at))
    )
    history_out: list[ApprovalHistoryOut] = []
    if ap_req:
        hist_rows = db.scalars(
            select(ApprovalHistory)
            .where(ApprovalHistory.approval_request_id == ap_req.id)
            .order_by(ApprovalHistory.created_at.asc())
        ).all()
        for h in hist_rows:
            actor = db.scalar(select(User).where(User.id == h.actor_user_id)) if h.actor_user_id else None
            history_out.append(
                ApprovalHistoryOut(
                    id=h.id,
                    action=h.action,
                    actor_name=actor.full_name if actor else "System",
                    comment=h.comment,
                    created_at=h.created_at,
                )
            )

    return PurchaseOrderOut(
        id=po.id,
        po_number=po.po_number,
        supplier_id=po.supplier_id,
        supplier_name=sup.name if sup else "Unassigned",
        warehouse_id=po.warehouse_id,
        warehouse_name=wh.name if wh else "Unassigned",
        status=po.status,
        subtotal=po.subtotal,
        tax_rate=po.tax_rate,
        tax_amount=po.tax_amount,
        total_amount=po.total_amount,
        ai_generated=po.ai_generated,
        ai_rationale=po.ai_rationale,
        notes=po.notes,
        is_demo=po.is_demo,
        created_at=po.created_at,
        updated_at=po.updated_at,
        items=items_out,
        approval_history=history_out,
    )


@router.get("/orders", response_model=list[PurchaseOrderOut])
def list_purchase_orders(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    status_filter: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = (
        select(PurchaseOrder)
        .where(PurchaseOrder.organization_id == ctx.organization_id)
        .order_by(desc(PurchaseOrder.created_at))
    )
    if status_filter:
        stmt = stmt.where(PurchaseOrder.status == status_filter)
    pos = db.scalars(stmt).all()
    return [_po_to_out(db, po) for po in pos]


@router.get("/orders/{po_id}", response_model=PurchaseOrderOut)
def get_purchase_order(
    po_id: str,
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(
            PurchaseOrder.id == po_id,
            PurchaseOrder.organization_id == ctx.organization_id,
        )
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found.")
    return _po_to_out(db, po)


@router.post("/orders", response_model=PurchaseOrderOut, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    sup = db.scalar(
        select(Supplier).where(Supplier.id == payload.supplier_id, Supplier.organization_id == ctx.organization_id)
    )
    if not sup:
        raise HTTPException(status_code=404, detail="Supplier not found.")

    org = db.scalar(select(Organization).where(Organization.id == ctx.organization_id))
    tax_rate = payload.tax_rate if payload.tax_rate is not None else (org.tax_rate if org else 0.08)

    wh_id = payload.warehouse_id
    if not wh_id:
        wh = db.scalar(select(Warehouse).where(Warehouse.organization_id == ctx.organization_id))
        wh_id = wh.id if wh else None

    po_number = f"PO-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{str(uuid.uuid4())[:4].upper()}"
    initial_status = "Pending Approval" if payload.submit_for_approval else "Draft"

    po = PurchaseOrder(
        organization_id=ctx.organization_id,
        po_number=po_number,
        supplier_id=sup.id,
        warehouse_id=wh_id,
        created_by=ctx.user_id,
        status=initial_status,
        tax_rate=tax_rate,
        ai_generated=payload.ai_generated,
        ai_rationale=payload.ai_rationale,
        notes=payload.notes,
        is_demo=False,
    )
    db.add(po)
    db.flush()

    subtotal = 0.0
    for item_in in payload.items:
        prod = db.scalar(
            select(Product).where(Product.id == item_in.product_id, Product.organization_id == ctx.organization_id)
        )
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product {item_in.product_id} not found.")
        unit_cost = item_in.unit_cost if item_in.unit_cost is not None else prod.purchase_price
        line_total = round(unit_cost * item_in.quantity, 2)
        subtotal += line_total
        db.add(
            PurchaseOrderItem(
                organization_id=ctx.organization_id,
                purchase_order_id=po.id,
                product_id=prod.id,
                quantity=item_in.quantity,
                unit_cost=unit_cost,
                line_total=line_total,
                is_demo=False,
            )
        )

    po.subtotal = round(subtotal, 2)
    po.tax_amount = round(po.subtotal * tax_rate, 2)
    po.total_amount = round(po.subtotal + po.tax_amount, 2)

    if payload.submit_for_approval:
        ap_req = ApprovalRequest(
            organization_id=ctx.organization_id,
            entity_type="PURCHASE_ORDER",
            entity_id=po.id,
            requested_by=ctx.user_id,
            status="PENDING",
            summary=f"Approve {po.po_number} (${po.total_amount:,.2f}) to {sup.name}",
            payload_snapshot={"po_number": po.po_number, "total_amount": po.total_amount},
        )
        db.add(ap_req)
        db.flush()
        db.add(
            ApprovalHistory(
                organization_id=ctx.organization_id,
                approval_request_id=ap_req.id,
                actor_user_id=ctx.user_id,
                action="SUBMITTED",
                comment="Submitted for human approval.",
            )
        )

    db.commit()
    db.refresh(po)
    return _po_to_out(db, po)


@router.post("/orders/{po_id}/submit", response_model=PurchaseOrderOut)
def submit_purchase_order(
    po_id: str,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.organization_id == ctx.organization_id)
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found.")
    if po.status != "Draft":
        raise HTTPException(status_code=400, detail=f"Only Draft orders can be submitted (current: {po.status}).")

    existing_pending = db.scalar(
        select(ApprovalRequest).where(
            ApprovalRequest.organization_id == ctx.organization_id,
            ApprovalRequest.entity_type == "PURCHASE_ORDER",
            ApprovalRequest.entity_id == po.id,
            ApprovalRequest.status == "PENDING",
        )
    )
    if existing_pending:
        raise HTTPException(status_code=409, detail="An approval request is already pending for this purchase order.")

    po.status = "Pending Approval"
    ap_req = ApprovalRequest(
        organization_id=ctx.organization_id,
        entity_type="PURCHASE_ORDER",
        entity_id=po.id,
        requested_by=ctx.user_id,
        status="PENDING",
        summary=f"Approve {po.po_number} (${po.total_amount:,.2f})",
        payload_snapshot={"po_number": po.po_number, "total_amount": po.total_amount},
    )
    db.add(ap_req)
    db.flush()
    db.add(
        ApprovalHistory(
            organization_id=ctx.organization_id,
            approval_request_id=ap_req.id,
            actor_user_id=ctx.user_id,
            action="SUBMITTED",
            comment="Submitted for manager approval.",
        )
    )
    db.commit()
    db.refresh(po)
    return _po_to_out(db, po)


def _get_or_create_ap_req(db: Session, po: PurchaseOrder, user_id: str) -> ApprovalRequest:
    ap_req = db.scalar(
        select(ApprovalRequest)
        .where(
            ApprovalRequest.organization_id == po.organization_id,
            ApprovalRequest.entity_id == po.id,
            ApprovalRequest.entity_type == "PURCHASE_ORDER",
        )
        .order_by(desc(ApprovalRequest.created_at))
    )
    if not ap_req:
        ap_req = ApprovalRequest(
            organization_id=po.organization_id,
            entity_type="PURCHASE_ORDER",
            entity_id=po.id,
            requested_by=user_id,
            status="PENDING",
            summary=f"Approval for {po.po_number}",
        )
        db.add(ap_req)
        db.flush()
    return ap_req


@router.post("/orders/{po_id}/approve", response_model=PurchaseOrderOut)
def approve_purchase_order(
    po_id: str,
    payload: PurchaseOrderDecision,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_APPROVER))],
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.organization_id == ctx.organization_id)
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found.")
    if po.status != "Pending Approval":
        raise HTTPException(status_code=400, detail=f"Only Pending Approval orders can be approved (current: {po.status}).")

    po.status = "Approved"
    ap_req = _get_or_create_ap_req(db, po, ctx.user_id)
    ap_req.status = "APPROVED"
    ap_req.decided_at = datetime.now(timezone.utc)
    db.add(
        ApprovalHistory(
            organization_id=ctx.organization_id,
            approval_request_id=ap_req.id,
            actor_user_id=ctx.user_id,
            action="APPROVED",
            comment=payload.comment or "Approved by authorized approver.",
        )
    )
    db.commit()
    store_memory(
        db,
        ctx.organization_id,
        memory_type="episodic",
        title=f"Approved PO {po.po_number}",
        content=f"Purchase order {po.po_number} (${po.total_amount:,.2f}) approved by {ctx.user.full_name}. Note: {payload.comment or 'None'}",
        metadata_json={"po_id": po.id, "total_amount": po.total_amount},
        importance_score=0.75,
    )
    db.refresh(po)
    return _po_to_out(db, po)


@router.post("/orders/{po_id}/reject", response_model=PurchaseOrderOut)
def reject_purchase_order(
    po_id: str,
    payload: PurchaseOrderDecision,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_APPROVER))],
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.organization_id == ctx.organization_id)
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found.")
    if po.status not in ("Pending Approval", "Draft"):
        raise HTTPException(status_code=400, detail=f"Cannot reject order in status '{po.status}'.")

    po.status = "Rejected"
    ap_req = _get_or_create_ap_req(db, po, ctx.user_id)
    ap_req.status = "REJECTED"
    ap_req.decided_at = datetime.now(timezone.utc)
    db.add(
        ApprovalHistory(
            organization_id=ctx.organization_id,
            approval_request_id=ap_req.id,
            actor_user_id=ctx.user_id,
            action="REJECTED",
            comment=payload.comment or "Rejected by approver.",
        )
    )
    db.commit()
    store_memory(
        db,
        ctx.organization_id,
        memory_type="feedback",
        title=f"Rejected PO {po.po_number}",
        content=f"Purchase order {po.po_number} was rejected. Reason: {payload.comment or 'Not specified'}",
        metadata_json={"po_id": po.id, "total_amount": po.total_amount},
        importance_score=0.85,
    )
    db.refresh(po)
    return _po_to_out(db, po)


@router.post("/orders/{po_id}/send", response_model=PurchaseOrderOut)
def mark_purchase_order_sent(
    po_id: str,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER, ROLE_APPROVER))],
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.organization_id == ctx.organization_id)
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found.")
    if po.status != "Approved":
        raise HTTPException(
            status_code=403,
            detail="Purchase order must be explicitly APPROVED before it can be sent to supplier.",
        )
    po.status = "Sent"
    ap_req = _get_or_create_ap_req(db, po, ctx.user_id)
    db.add(
        ApprovalHistory(
            organization_id=ctx.organization_id,
            approval_request_id=ap_req.id,
            actor_user_id=ctx.user_id,
            action="SENT",
            comment="Dispatched to supplier after human approval.",
        )
    )
    db.commit()
    db.refresh(po)
    return _po_to_out(db, po)


@router.post("/orders/{po_id}/receive", response_model=PurchaseOrderOut)
def mark_purchase_order_received(
    po_id: str,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.organization_id == ctx.organization_id)
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found.")
    if po.status not in ("Approved", "Sent"):
        raise HTTPException(status_code=400, detail=f"Cannot receive order in status '{po.status}'.")

    wh_id = po.warehouse_id
    if not wh_id:
        wh = db.scalar(select(Warehouse).where(Warehouse.organization_id == ctx.organization_id))
        wh_id = wh.id if wh else None

    for item in po.items:
        target_wh_id = wh_id
        if not target_wh_id:
            prod = db.scalar(select(Product).where(Product.id == item.product_id))
            target_wh_id = prod.warehouse_id if prod else None
        if target_wh_id:
            inv = db.scalar(
                select(Inventory).where(
                    Inventory.organization_id == ctx.organization_id,
                    Inventory.product_id == item.product_id,
                    Inventory.warehouse_id == target_wh_id,
                )
            )
            if inv:
                inv.quantity_on_hand += item.quantity
            else:
                db.add(
                    Inventory(
                        organization_id=ctx.organization_id,
                        product_id=item.product_id,
                        warehouse_id=target_wh_id,
                        quantity_on_hand=item.quantity,
                    )
                )
            db.add(
                InventoryMovement(
                    organization_id=ctx.organization_id,
                    product_id=item.product_id,
                    warehouse_id=target_wh_id,
                    movement_type="IN",
                    quantity_change=item.quantity,
                    reference_type="PURCHASE_ORDER",
                    reference_id=po.id,
                    notes=f"Received via {po.po_number}",
                )
            )

    po.status = "Received"
    ap_req = _get_or_create_ap_req(db, po, ctx.user_id)
    db.add(
        ApprovalHistory(
            organization_id=ctx.organization_id,
            approval_request_id=ap_req.id,
            actor_user_id=ctx.user_id,
            action="RECEIVED",
            comment="Stock received and added to warehouse inventory.",
        )
    )
    db.commit()
    db.refresh(po)
    return _po_to_out(db, po)


@router.post("/orders/{po_id}/cancel", response_model=PurchaseOrderOut)
def cancel_purchase_order(
    po_id: str,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER, ROLE_APPROVER))],
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.organization_id == ctx.organization_id)
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found.")
    if po.status == "Received":
        raise HTTPException(status_code=400, detail="Cannot cancel an already received purchase order.")
    po.status = "Cancelled"
    db.commit()
    db.refresh(po)
    return _po_to_out(db, po)


@router.get("/approvals")
def list_approvals(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    reqs = db.scalars(
        select(ApprovalRequest)
        .where(ApprovalRequest.organization_id == ctx.organization_id)
        .order_by(desc(ApprovalRequest.created_at))
    ).all()
    return [
        {
            "id": r.id,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "status": r.status,
            "summary": r.summary,
            "payload_snapshot": r.payload_snapshot,
            "created_at": r.created_at,
            "decided_at": r.decided_at,
        }
        for r in reqs
    ]
