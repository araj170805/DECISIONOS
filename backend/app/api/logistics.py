from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ROLE_LOGISTICS_MANAGER, CurrentContext, get_current_context, require_roles
from app.models import Customer, Order, RoutePlan, Supplier, Warehouse
from app.schemas.operations import RouteOptimizeRequest, RoutePlanOut
from app.services.logistics_service import optimize_delivery_route

router = APIRouter(prefix="/api/logistics", tags=["Logistics & Route Optimization"])


@router.get("/overview")
def get_logistics_overview(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    warehouses = db.scalars(
        select(Warehouse).where(Warehouse.organization_id == ctx.organization_id)
    ).all()
    suppliers = db.scalars(
        select(Supplier).where(Supplier.organization_id == ctx.organization_id)
    ).all()
    orders = db.scalars(
        select(Order).where(Order.organization_id == ctx.organization_id).order_by(desc(Order.order_date))
    ).all()
    customers = {
        c.id: c
        for c in db.scalars(select(Customer).where(Customer.organization_id == ctx.organization_id)).all()
    }
    routes = db.scalars(
        select(RoutePlan)
        .where(RoutePlan.organization_id == ctx.organization_id)
        .order_by(desc(RoutePlan.created_at))
        .limit(20)
    ).all()
    wh_map = {w.id: w.name for w in warehouses}

    return {
        "warehouses": [
            {
                "id": w.id,
                "name": w.name,
                "code": w.code,
                "address": w.address,
                "city": w.city,
                "state": w.state,
                "latitude": w.latitude,
                "longitude": w.longitude,
                "is_demo": w.is_demo,
            }
            for w in warehouses
        ],
        "suppliers": [
            {
                "id": s.id,
                "name": s.name,
                "address": s.address,
                "city": s.city,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "is_demo": s.is_demo,
            }
            for s in suppliers
        ],
        "orders": [
            {
                "id": o.id,
                "order_number": o.order_number,
                "customer_name": customers[o.customer_id].name if o.customer_id in customers else "Customer",
                "status": o.status,
                "delivery_address": o.delivery_address,
                "latitude": o.delivery_lat,
                "longitude": o.delivery_lng,
                "total_amount": o.total_amount,
                "warehouse_id": o.warehouse_id,
                "is_demo": o.is_demo,
            }
            for o in orders
        ],
        "saved_routes": [
            _route_to_out(r, wh_map.get(r.warehouse_id, "Warehouse")) for r in routes
        ],
    }


def _route_to_out(r: RoutePlan, wh_name: str) -> dict:
    saved_km = round(max(0.0, r.original_distance_km - r.optimized_distance_km), 2)
    saved_pct = round((saved_km / r.original_distance_km) * 100, 1) if r.original_distance_km > 0 else 0.0
    return {
        "id": r.id,
        "name": r.name,
        "warehouse_id": r.warehouse_id,
        "warehouse_name": wh_name,
        "routing_provider": r.routing_provider,
        "constraints_json": r.constraints_json,
        "original_sequence": r.original_sequence,
        "optimized_sequence": r.optimized_sequence,
        "original_distance_km": r.original_distance_km,
        "optimized_distance_km": r.optimized_distance_km,
        "original_duration_min": r.original_duration_min,
        "optimized_duration_min": r.optimized_duration_min,
        "distance_saved_km": saved_km,
        "distance_saved_pct": saved_pct,
        "route_geometry": r.route_geometry,
        "status": r.status,
        "is_demo": r.is_demo,
        "created_at": r.created_at,
    }


@router.post("/optimize", response_model=RoutePlanOut)
async def optimize_route(
    payload: RouteOptimizeRequest,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_LOGISTICS_MANAGER))],
    db: Session = Depends(get_db),
):
    wh = db.scalar(
        select(Warehouse).where(
            Warehouse.id == payload.warehouse_id,
            Warehouse.organization_id == ctx.organization_id,
        )
    )
    if not wh:
        raise HTTPException(status_code=404, detail="Selected warehouse not found.")
    if wh.latitude is None or wh.longitude is None:
        raise HTTPException(
            status_code=400,
            detail=f"Warehouse '{wh.name}' has no geographical coordinates. Please configure valid latitude/longitude.",
        )

    wh_node = {
        "name": wh.name,
        "address": f"{wh.address}, {wh.city}".strip(", "),
        "latitude": wh.latitude,
        "longitude": wh.longitude,
        "demand_units": 0,
    }
    dest_nodes = [d.model_dump() for d in payload.destinations]

    opt_result = await optimize_delivery_route(
        warehouse_node=wh_node,
        destinations=dest_nodes,
        vehicle_capacity=payload.vehicle_capacity,
        max_stops=payload.max_stops,
        return_to_depot=payload.return_to_depot,
    )

    plan = RoutePlan(
        organization_id=ctx.organization_id,
        warehouse_id=wh.id,
        created_by=ctx.user_id,
        name=payload.name,
        routing_provider=opt_result["routing_provider"],
        constraints_json={
            "vehicle_capacity": payload.vehicle_capacity,
            "max_stops": payload.max_stops,
            "return_to_depot": payload.return_to_depot,
        },
        original_sequence=opt_result["original_sequence"],
        optimized_sequence=opt_result["optimized_sequence"],
        original_distance_km=opt_result["original_distance_km"],
        optimized_distance_km=opt_result["optimized_distance_km"],
        original_duration_min=opt_result["original_duration_min"],
        optimized_duration_min=opt_result["optimized_duration_min"],
        route_geometry=opt_result["route_geometry"],
        status="SAVED" if payload.save_plan else "PROPOSED",
        is_demo=False,
    )
    if payload.save_plan:
        db.add(plan)
        db.commit()
        db.refresh(plan)

    return _route_to_out(plan, wh.name)


@router.get("/routes")
def list_saved_routes(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    routes = db.scalars(
        select(RoutePlan)
        .where(RoutePlan.organization_id == ctx.organization_id)
        .order_by(desc(RoutePlan.created_at))
    ).all()
    wh_map = {
        w.id: w.name
        for w in db.scalars(select(Warehouse).where(Warehouse.organization_id == ctx.organization_id)).all()
    }
    return [_route_to_out(r, wh_map.get(r.warehouse_id, "Warehouse")) for r in routes]
