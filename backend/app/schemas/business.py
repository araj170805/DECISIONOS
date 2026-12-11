from datetime import datetime
from pydantic import BaseModel, Field


class CategoryOut(BaseModel):
    id: str
    name: str
    description: str


class SupplierOut(BaseModel):
    id: str
    name: str
    contact_email: str
    phone: str
    address: str
    city: str
    latitude: float | None
    longitude: float | None
    default_lead_time_days: int
    reliability_score: float
    is_demo: bool


class SupplierCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    contact_email: str = ""
    phone: str = ""
    address: str = ""
    city: str = ""
    latitude: float | None = None
    longitude: float | None = None
    default_lead_time_days: int = Field(default=7, ge=1, le=120)


class WarehouseOut(BaseModel):
    id: str
    name: str
    code: str
    address: str
    city: str
    state: str
    country: str
    latitude: float | None
    longitude: float | None
    capacity_units: int
    is_demo: bool


class WarehouseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    code: str = Field(min_length=1, max_length=40)
    address: str = ""
    city: str = ""
    state: str = ""
    country: str = "USA"
    latitude: float | None = None
    longitude: float | None = None
    capacity_units: int = Field(default=10000, ge=1)


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=80)
    category_name: str = "General"
    description: str = ""
    purchase_price: float = Field(ge=0.0)
    selling_price: float = Field(ge=0.0)
    current_stock: int = Field(default=0, ge=0)
    reorder_level: int = Field(default=20, ge=0)
    lead_time_days: int = Field(default=7, ge=1, le=180)
    warehouse_id: str | None = None
    supplier_id: str | None = None


class ProductUpdate(BaseModel):
    name: str | None = None
    category_name: str | None = None
    description: str | None = None
    purchase_price: float | None = Field(default=None, ge=0.0)
    selling_price: float | None = Field(default=None, ge=0.0)
    current_stock: int | None = Field(default=None, ge=0)
    reorder_level: int | None = Field(default=None, ge=0)
    lead_time_days: int | None = Field(default=None, ge=1, le=180)
    warehouse_id: str | None = None
    supplier_id: str | None = None


class ProductOut(BaseModel):
    id: str
    name: str
    sku: str
    description: str
    category_id: str | None
    category_name: str
    supplier_id: str | None
    supplier_name: str
    warehouse_id: str | None
    warehouse_name: str
    purchase_price: float
    selling_price: float
    current_stock: int
    reorder_level: int
    lead_time_days: int
    stock_value: float
    stock_status: str
    is_demo: bool
    created_at: datetime


class InventoryMovementOut(BaseModel):
    id: str
    product_id: str
    product_name: str
    sku: str
    warehouse_name: str
    movement_type: str
    quantity_change: int
    reference_type: str
    notes: str
    is_demo: bool
    created_at: datetime


class StockAdjustmentRequest(BaseModel):
    product_id: str
    warehouse_id: str | None = None
    quantity_change: int
    movement_type: str = "ADJUSTMENT"
    notes: str = ""


class ForecastItemOut(BaseModel):
    product_id: str
    sku: str
    product_name: str
    category_name: str
    warehouse_name: str
    supplier_id: str | None
    supplier_name: str
    unit_cost: float
    current_stock: int
    avg_daily_sales: float
    recent_demand_trend_pct: float
    forecast_daily_demand: float
    forecast_30d_demand: float
    lead_time_days: int
    safety_stock_days: int
    safety_stock_units: int
    estimated_days_until_stockout: float | None
    estimated_stockout_date: str | None
    risk_level: str
    recommended_reorder_qty: int
    model_used: str
    model_limitations: str
    explanation: str
    data_points_used: int
    is_demo: bool
