from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime


# ============================================================
# Auth Schemas
# ============================================================


class UserCreate(BaseModel):
    email: str = Field(..., description="User email address")
    full_name: Optional[str] = Field(None, description="User full name")
    password: str = Field(..., min_length=8, description="User password")

    @validator("email")
    def validate_email(cls, v):
        if "@" not in v:
            raise ValueError("Invalid email format")
        return v


class UserLogin(BaseModel):
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="User password")


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    is_active: bool
    is_superuser: bool
    organization_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# Organization Schemas
# ============================================================


class OrganizationCreate(BaseModel):
    name: str = Field(..., description="Organization name")
    description: Optional[str] = Field(None, description="Organization description")


class OrganizationResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    created_at: datetime
    member_count: int = 0

    class Config:
        from_attributes = True


# ============================================================
# Product Schemas
# ============================================================


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, description="Product name")
    sku: str = Field(..., min_length=1, max_length=64, description="Product SKU")
    description: Optional[str] = Field(None, description="Product description")
    category_id: Optional[int] = Field(None, description="Category ID")
    purchase_price: float = Field(
        0.0, ge=0, description="Purchase price"
    )
    selling_price: float = Field(
        0.01, gt=0, description="Selling price"
    )
    current_stock: int = Field(
        0, ge=0, description="Current stock quantity"
    )
    reorder_level: int = Field(
        5, ge=1, description="Reorder level"
    )
    lead_time_days: int = Field(
        7, ge=1, description="Lead time in days"
    )
    target_stock: Optional[int] = Field(
        None, ge=0, description="Target stock level"
    )
    warehouse_id: Optional[int] = Field(
        None, description="Warehouse ID"
    )
    supplier_id: Optional[int] = Field(
        None, description="Supplier ID"
    )


class ProductResponse(BaseModel):
    id: int
    name: str
    sku: str
    description: Optional[str] = None
    category_id: Optional[int] = None
    purchase_price: float
    selling_price: float
    current_stock: int
    reorder_level: int
    lead_time_days: int
    target_stock: Optional[int] = None
    warehouse_id: Optional[int] = None
    supplier_id: Optional[int] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    sku: Optional[str] = Field(None, min_length=1, max_length=64)
    description: Optional[str] = Field(None)
    purchase_price: Optional[float] = Field(None, ge=0)
    selling_price: Optional[float] = Field(None, gt=0)
    current_stock: Optional[int] = Field(None, ge=0)
    reorder_level: Optional[int] = Field(None, ge=1)
    lead_time_days: Optional[int] = Field(None, ge=1)
    target_stock: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = Field(None)


# ============================================================
# Warehouse Schemas
# ============================================================


class WarehouseCreate(BaseModel):
    name: str = Field(..., min_length=1, description="Warehouse name")
    code: str = Field(
        ..., min_length=1, max_length=16, description="Warehouse code"
    )
    address: Optional[str] = Field(None, description="Warehouse address")
    city: Optional[str] = Field(None, description="City")
    state: Optional[str] = Field(None, description="State/Province")
    country: Optional[str] = Field(None, description="Country")
    postal_code: Optional[str] = Field(None, description="Postal code")


class WarehouseResponse(BaseModel):
    id: int
    name: str
    code: str
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# Supplier Schemas
# ============================================================


class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=1, description="Supplier name")
    contact_name: Optional[str] = Field(None, description="Contact person")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    address: Optional[str] = Field(None, description="Supplier address")
    lead_time_default: Optional[int] = Field(
        7, ge=1, description="Default lead time in days"
    )


class SupplierResponse(BaseModel):
    id: int
    name: str
    contact_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    lead_time_default: Optional[int] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# Inventory Schemas
# ============================================================


class InventoryCreate(BaseModel):
    product_id: int = Field(..., description="Product ID")
    warehouse_id: int = Field(..., description="Warehouse ID")
    quantity: int = Field(
        0, ge=0, description="Initial quantity"
    )
    reorder_point: int = Field(
        5, ge=1, description="Reorder point"
    )


class InventoryResponse(BaseModel):
    id: int
    product_id: int
    warehouse_id: int
    quantity: int
    reorder_point: int
    last_restocked: Optional[datetime] = None
    last_counted: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============================================================
# Sale Schemas
# ============================================================


class SaleItemCreate(BaseModel):
    product_id: int = Field(..., description="Product ID")
    quantity: int = Field(..., ge=1, description="Sale quantity")
    discount_percent: float = Field(
        0.0, ge=0, le=100, description="Discount percentage"
    )


class SaleItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: float
    discount_percent: float

    class Config:
        from_attributes = True


class SaleCreate(BaseModel):
    customer_id: Optional[int] = Field(None, description="Customer ID")
    items: List[SaleItemCreate] = Field(
        ..., min_items=1, description="Sale items"
    )


class SaleResponse(BaseModel):
    id: int
    customer_id: Optional[int] = None
    sale_date: datetime
    total_amount: float
    status: str
    created_at: datetime
    items: List[SaleItemResponse] = []

    class Config:
        from_attributes = True


# ============================================================
# Order Schemas
# ============================================================


class OrderItemCreate(BaseModel):
    product_id: int = Field(..., description="Product ID")
    quantity: int = Field(..., ge=1, description="Order quantity")
    discount_percent: float = Field(
        0.0, ge=0, le=100, description="Discount percentage"
    )


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: float
    discount_percent: float

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    id: int
    order_number: str
    customer_id: Optional[int] = None
    status: str
    subtotal: float
    tax: float
    total: float
    notes: Optional[str] = None
    created_at: datetime
    shipped_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    items: List[OrderItemResponse] = []

    class Config:
        from_attributes = True


class OrderCreate(BaseModel):
    customer_id: Optional[int] = Field(None, description="Customer ID")
    items: List[OrderItemCreate] = Field(
        ..., min_items=1, description="Order items"
    )


# ============================================================
# Purchase Order Schemas
# ============================================================


class PurchaseOrderItemCreate(BaseModel):
    product_id: int = Field(..., description="Product ID")
    quantity: int = Field(..., ge=1, description="Order quantity")
    discount_percent: float = Field(
        0.0, ge=0, le=100, description="Discount percentage"
    )


class PurchaseOrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: float
    discount_percent: float

    class Config:
        from_attributes = True


class PurchaseOrderCreate(BaseModel):
    supplier_id: int = Field(..., description="Supplier ID")
    items: List[PurchaseOrderItemCreate] = Field(
        ..., min_items=1, description="Purchase order items"
    )


class PurchaseOrderResponse(BaseModel):
    id: int
    po_number: str
    supplier_id: int
    status: str
    subtotal: float
    tax: float
    total: float
    shipping_cost: float
    notes: Optional[str] = None
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    sent_at: Optional[datetime] = None
    received_at: Optional[datetime] = None
    supplier_name: str = ""
    items: List[PurchaseOrderItemResponse] = []

    class Config:
        from_attributes = True


class PurchaseOrderUpdate(BaseModel):
    status: Optional[str] = Field(None, description="New status")
    approved_by: Optional[int] = Field(None, description="Approver user ID")


# ============================================================
# Approval Schemas
# ============================================================


class ApprovalRequestCreate(BaseModel):
    resource_type: str = Field(
        ..., description="Resource type: purchase_order or order"
    )
    resource_id: int = Field(..., description="Resource ID")
    justified_by: str = Field(
        ..., description="Justification for approval"
    )


class ApprovalRequestResponse(BaseModel):
    id: int
    resource_type: str
    resource_id: int
    status: str
    requested_by: int
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    justification: str
    created_at: datetime


# ============================================================
# Conversation Schemas
# ============================================================


class ConversationCreate(BaseModel):
    title: Optional[str] = Field(None, description="Conversation title")
    agent_type: Optional[str] = Field(None, description="Agent type")


class ConversationResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    title: Optional[str] = None
    agent_type: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    role: str = Field(..., description="Message role: user or assistant")
    content: str = Field(..., description="Message content")


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    tool_calls: Dict[str, Any] = {}
    tool_responses: Dict[str, Any] = {}
    created_at: datetime


# ============================================================
# Agent Schemas
# ============================================================


class AgentRunCreate(BaseModel):
    agent_type: str = Field(..., description="Type of agent")
    input_query: str = Field(..., description="Natural language query")


class AgentRunResponse(BaseModel):
    id: int
    agent_type: str
    status: str
    input_query: str
    output_summary: Optional[str] = None
    execution_time: Optional[float] = None
    tokens_used: Optional[int] = None
    created_at: datetime


class AgentExecutionLogCreate(BaseModel):
    agent_run_id: int = Field(..., description="Agent run ID")
    step: str = Field(..., description="Execution step")
    status: str = Field(..., description="Step status")
    details: Dict[str, Any] = Field(
        {}, description="Step details"
    )


# ============================================================
# Memory Schemas
# ============================================================


class AgentMemoryCreate(BaseModel):
    memory_type: str = Field(
        ..., description="Memory type: short_term, long_term, episodic, feedback"
    )
    key: str = Field(..., description="Memory key")
    value: Dict[str, Any] = Field(
        ..., description="Memory value"
    )
    expiry_at: Optional[datetime] = Field(None, description="Expiry datetime")


class AgentMemoryResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    organization_id: Optional[int] = None
    memory_type: str
    key: str
    value: Dict[str, Any]
    expiry_at: Optional[datetime] = None
    created_at: datetime


class BusinessPreferenceCreate(BaseModel):
    organization_id: int = Field(
        ..., description="Organization ID"
    )
    key: str = Field(..., description="Preference key")
    value: Dict[str, Any] = Field(
        ..., description="Preference value"
    )
    category: Optional[str] = Field(
        "general", description="Preference category"
    )


class BusinessPreferenceResponse(BaseModel):
    id: int
    organization_id: int
    key: str
    value: Dict[str, Any]
    category: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class RecommendationHistoryCreate(BaseModel):
    user_id: Optional[int] = Field(None, description="User ID")
    organization_id: int = Field(
        ..., description="Organization ID"
    )
    agent_type: str = Field(..., description="Agent type")
    input_query: str = Field(..., description="Input query")
    recommendation: Dict[str, Any] = Field(
        ..., description="Recommendation"
    )
    data_context: Dict[str, Any] = Field(
        {}, description="Data context"
    )


class RecommendationHistoryResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    organization_id: int
    agent_type: str
    input_query: str
    recommendation: Dict[str, Any]
    data_context: Dict[str, Any]
    user_decision: Optional[str] = None
    outcome: Optional[str] = None
    created_at: datetime


class FeedbackCreate(BaseModel):
    user_id: Optional[int] = Field(None, description="User ID")
    organization_id: int = Field(
        ..., description="Organization ID"
    )
    agent_type: str = Field(..., description="Agent type")
    context: Optional[str] = Field(None, description="Feedback context")
    rating: Optional[int] = Field(
        None, ge=1, le=5, description="Rating 1-5"
    )
    comment: Optional[str] = Field(None, description="Comment")


class FeedbackResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    organization_id: int
    agent_type: str
    context: Optional[str] = None
    rating: Optional[int] = None
    comment: Optional[str] = None
    created_at: datetime


# ============================================================
# Route Plan Schemas
# ============================================================


class RoutePlanCreate(BaseModel):
    name: str = Field(..., min_length=1, description="Route plan name")
    description: Optional[str] = Field(
        None, description="Route plan description"
    )
    warehouse_id: int = Field(
        ..., description="Warehouse ID"
    )
    destination_name: str = Field(
        ..., min_length=1, description="Destination name"
    )
    destination_address: str = Field(
        ..., min_length=1, description="Destination address"
    )


class RoutePlanResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    organization_id: Optional[int] = None
    warehouse_id: int
    destination_name: str
    destination_address: str
    original_distance_km: Optional[float] = None
    original_duration_min: Optional[int] = None
    optimized_distance_km: Optional[float] = None
    optimized_duration_min: Optional[int] = None
    steps: Dict[str, Any] = {}
    status: str = Field(
        default="draft", description="Route plan status"
    )
    created_at: datetime

    class Config:
        from_attributes = True


class RoutePlanUpdate(BaseModel):
    status: Optional[str] = Field(None, description="New status")
    name: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = Field(None)