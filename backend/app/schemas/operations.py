from datetime import datetime
from pydantic import BaseModel, Field


class POItemInput(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)
    unit_cost: float | None = Field(default=None, ge=0.0)


class PurchaseOrderCreate(BaseModel):
    supplier_id: str
    warehouse_id: str | None = None
    items: list[POItemInput] = Field(min_length=1)
    tax_rate: float | None = Field(default=None, ge=0.0, le=0.5)
    notes: str = ""
    ai_generated: bool = False
    ai_rationale: str = ""
    submit_for_approval: bool = False


class PurchaseOrderDecision(BaseModel):
    comment: str = ""


class POItemOut(BaseModel):
    id: str
    product_id: str
    product_name: str
    sku: str
    quantity: int
    unit_cost: float
    line_total: float


class ApprovalHistoryOut(BaseModel):
    id: str
    action: str
    actor_name: str
    comment: str
    created_at: datetime


class PurchaseOrderOut(BaseModel):
    id: str
    po_number: str
    supplier_id: str | None
    supplier_name: str
    warehouse_id: str | None
    warehouse_name: str
    status: str
    subtotal: float
    tax_rate: float
    tax_amount: float
    total_amount: float
    ai_generated: bool
    ai_rationale: str
    notes: str
    is_demo: bool
    created_at: datetime
    updated_at: datetime
    items: list[POItemOut] = []
    approval_history: list[ApprovalHistoryOut] = []


class DestinationStop(BaseModel):
    id: str | None = None
    name: str
    address: str = ""
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    demand_units: int = Field(default=10, ge=0)
    order_id: str | None = None


class RouteOptimizeRequest(BaseModel):
    warehouse_id: str
    name: str = Field(default="Optimized Delivery Plan", min_length=2, max_length=180)
    destinations: list[DestinationStop] = Field(min_length=1)
    vehicle_capacity: int = Field(default=500, ge=1)
    max_stops: int | None = Field(default=None, ge=1)
    return_to_depot: bool = True
    save_plan: bool = True


class RoutePlanOut(BaseModel):
    id: str
    name: str
    warehouse_id: str
    warehouse_name: str
    routing_provider: str
    constraints_json: dict
    original_sequence: list[dict]
    optimized_sequence: list[dict]
    original_distance_km: float
    optimized_distance_km: float
    original_duration_min: float
    optimized_duration_min: float
    distance_saved_km: float
    distance_saved_pct: float
    route_geometry: list[list[float]]
    status: str
    is_demo: bool
    created_at: datetime
