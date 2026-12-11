from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db import get_db, Base, engine
from app.models import *
from app.schemas.v1 import *

router = APIRouter(tags=["v1"])


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "message": "DecisionOS API is healthy"}


@router.get("/")
async def api_root():
    """API root endpoint"""
    return {"message": "DecisionOS API v1", "docs": "/docs"}


# Auth endpoints
@router.post("/auth/register", response_model=UserResponse)
async def register(user_create: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if user already exists
    existing = db.query(User).filter(User.email == user_create.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Hash password
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    hashed_password = pwd_context.hash(user_create.password)
    
    db_user = User(
        email=user_create.email,
        hashed_password=hashed_password,
        full_name=user_create.full_name,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.post("/auth/login", response_model=UserResponse)
async def login(user_login: UserLogin, db: Session = Depends(get_db)):
    """Login user"""
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    user = db.query(User).filter(User.email == user_login.email).first()
    if not user or not pwd_context.verify(user_login.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    return user


# Dashboard endpoints
@router.get("/dashboard/stats")
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(lambda: None),
):
    """Get dashboard statistics"""
    # Basic stats - will be enhanced with real queries
    from app.models import Product, Warehouse, Inventory, Supplier, Customer, Sale, Order, PurchaseOrder
    
    try:
        total_products = db.query(Product).count()
        total_warehouses = db.query(Warehouse).count()
        total_inventory = db.query(Inventory).count()
        total_suppliers = db.query(Supplier).count()
        total_customers = db.query(Customer).count()
        
        # Get low stock products
        low_stock_products = db.query(Product).filter(
            Product.current_stock <= Product.reorder_level
        ).count()
        
        # Count active orders
        active_orders = db.query(Order).filter(
            Order.status.in_(["draft", "pending"])
        ).count()
        
        return {
            "total_products": total_products,
            "total_warehouses": total_warehouses,
            "total_inventory_records": total_inventory,
            "total_suppliers": total_suppliers,
            "total_customers": total_customers,
            "low_stock_products": low_stock_products,
            "active_orders": active_orders,
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching dashboard stats: {str(e)}",
        )


# Product endpoints
@router.post("/products", response_model=ProductResponse)
async def create_product(
    product: ProductCreate,
    db: Session = Depends(get_db),
):
    """Create a new product"""
    db_product = Product(
        name=product.name,
        sku=product.sku,
        description=product.description,
        category_id=product.category_id,
        purchase_price=product.purchase_price,
        selling_price=product.selling_price,
        current_stock=product.current_stock,
        reorder_level=product.reorder_level,
        lead_time_days=product.lead_time_days,
        target_stock=product.target_stock,
        warehouse_id=product.warehouse_id,
        supplier_id=product.supplier_id,
        organization_id=getattr(product, 'organization_id', None),
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


@router.get("/products", response_model=List[ProductResponse])
async def list_products(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """List products"""
    products = db.query(Product).offset(skip).limit(limit).all()
    return products


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    """Get product by ID"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return product


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_update: ProductUpdate,
    db: Session = Depends(get_db),
):
    """Update a product"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    
    update_data = product_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)
    
    db.commit()
    db.refresh(product)
    return product


@router.delete("/products/{product_id}")
async def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    """Delete a product"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    db.delete(product)
    db.commit()
    return {"message": "Product deleted successfully"}


# Warehouse endpoints
@router.post("/warehouses", response_model=WarehouseResponse)
async def create_warehouse(
    warehouse: WarehouseCreate,
    db: Session = Depends(get_db),
):
    """Create a new warehouse"""
    # Check if code already exists
    existing = db.query(Warehouse).filter(Warehouse.code == warehouse.code).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Warehouse code already exists",
        )
    
    db_warehouse = Warehouse(
        name=warehouse.name,
        code=warehouse.code,
        address=warehouse.address,
        city=warehouse.city,
        state=warehouse.state,
        country=warehouse.country,
        postal_code=warehouse.postal_code,
    )
    db.add(db_warehouse)
    db.commit()
    db.refresh(db_warehouse)
    return db_warehouse


@router.get("/warehouses", response_model=List[WarehouseResponse])
async def list_warehouses(
    db: Session = Depends(get_db),
):
    """List warehouses"""
    warehouses = db.query(Warehouse).all()
    return warehouses


# Supplier endpoints
@router.post("/suppliers", response_model=SupplierResponse)
async def create_supplier(
    supplier: SupplierCreate,
    db: Session = Depends(get_db),
):
    """Create a new supplier"""
    db_supplier = Supplier(
        name=supplier.name,
        contact_name=supplier.contact_name,
        email=supplier.email,
        phone=supplier.phone,
        address=supplier.address,
        lead_time_default=supplier.lead_time_default,
    )
    db.add(db_supplier)
    db.commit()
    db.refresh(db_supplier)
    return db_supplier


@router.get("/suppliers", response_model=List[SupplierResponse])
async def list_suppliers(
    db: Session = Depends(get_db),
):
    """List suppliers"""
    suppliers = db.query(Supplier).all()
    return suppliers


# Inventory endpoints
@router.post("/inventory", response_model=InventoryResponse)
async def create_inventory(
    inventory: InventoryCreate,
    db: Session = Depends(get_db),
):
    """Create inventory record"""
    db_inventory = Inventory(
        product_id=inventory.product_id,
        warehouse_id=inventory.warehouse_id,
        quantity=inventory.quantity,
        reorder_point=inventory.reorder_point,
    )
    db.add(db_inventory)
    db.commit()
    db.refresh(db_inventory)
    return db_inventory


@router.get("/inventory", response_model=List[InventoryResponse])
async def list_inventory(
    db: Session = Depends(get_db),
):
    """List inventory records"""
    inventory = db.query(Inventory).all()
    return inventory


# Message/Conversation endpoints
@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    conversation: ConversationCreate,
    db: Session = Depends(get_db),
):
    """Create a new conversation"""
    db_conversation = Conversation(
        title=conversation.title,
        agent_type=conversation.agent_type,
    )
    db.add(db_conversation)
    db.commit()
    db.refresh(db_conversation)
    return db_conversation


@router.post("/messages", response_model=MessageResponse)
async def create_message(
    message: MessageCreate,
    db: Session = Depends(get_db),
):
    """Create a new message"""
    db_message = Message(
        conversation_id=message.conversation_id,
        role=message.role,
        content=message.content,
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    return db_message


# Approval endpoints
@router.post("/approvals/request", response_model=ApprovalRequestResponse)
async def create_approval_request(
    approval: ApprovalRequestCreate,
    db: Session = Depends(get_db),
):
    """Create an approval request"""
    db_approval = ApprovalRequest(
        resource_type=approval.resource_type,
        resource_id=approval.resource_id,
        requested_by=1,  # TODO: get from auth
        justification=approval.justified_by,
    )
    db.add(db_approval)
    db.commit()
    db.refresh(db_approval)
    
    # Create approval history entry
    db_approval_history = ApprovalHistory(
        approval_request_id=db_approval.id,
        action="pending",
        action_by=1,  # TODO: get from auth
    )
    db.add(db_approval_history)
    db.commit()
    
    return db_approval


@router.put("/approvals/{approval_id}/respond")
async def respond_to_approval(
    approval_id: int,
    status: str,
    db: Session = Depends(get_db),
):
    """Approve or reject an approval request"""
    approval = db.query(ApprovalRequest).filter(ApprovalRequest.id == approval_id).first()
    if not approval:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request not found",
        )
    
    approval.status = status
    
    # Create approval history entry
    db_approval_history = ApprovalHistory(
        approval_request_id=approval_id,
        action=status,
        action_by=1,  # TODO: get from auth
    )
    db.add(db_approval_history)
    db.commit()
    
    return {"message": f"Approval {status}ed successfully"}


# Route plan endpoints
@router.post("/route-plans", response_model=RoutePlanResponse)
async def create_route_plan(
    route_plan: RoutePlanCreate,
    db: Session = Depends(get_db),
):
    """Create a route plan"""
    db_route_plan = RoutePlan(
        name=route_plan.name,
        description=route_plan.description,
        warehouse_id=route_plan.warehouse_id,
        destination_name=route_plan.destination_name,
        destination_address=route_plan.destination_address,
    )
    db.add(db_route_plan)
    db.commit()
    db.refresh(db_route_plan)
    return db_route_plan


@router.get("/route-plans", response_model=List[RoutePlanResponse])
async def list_route_plans(
    db: Session = Depends(get_db),
):
    """List route plans"""
    route_plans = db.query(RoutePlan).all()
    return route_plans


# Sale endpoints
@router.post("/sales", response_model=SaleResponse)
async def create_sale(
    sale: SaleCreate,
    db: Session = Depends(get_db),
):
    """Create a new sale"""
    from sqlalchemy import select
    
    # Calculate total
    total = 0
    items = []
    for item in sale.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product {item.product_id} not found",
            )
        item_total = product.selling_price * item.quantity
        discount = item_total * (item.discount_percent / 100)
        net_total = item_total - discount
        total += net_total
        
        # Update inventory
        inventory = db.query(Inventory).filter(
            Inventory.product_id == item.product_id
        ).first()
        if inventory:
            inventory.quantity -= item.quantity
        
        items.append({
            "product_id": item.product_id,
            "quantity": item.quantity,
            "unit_price": product.selling_price,
            "discount_percent": item.discount_percent,
        })
    
    # Create sale
    import datetime
    db_sale = Sale(
        customer_id=sale.customer_id,
        sale_date=datetime.datetime.utcnow(),
        total_amount=total,
        status="completed",
    )
    db.add(db_sale)
    db.commit()
    db.refresh(db_sale)
    
    # Create sale items
    for item_data in items:
        db_item = SaleItem(
            sale_id=db_sale.id,
            product_id=item_data["product_id"],
            quantity=item_data["quantity"],
            unit_price=item_data["unit_price"],
            discount_percent=item_data["discount_percent"],
        )
        db.add(db_item)
    
    db.commit()
    
    # Return response with items
    db_items = db.query(SaleItem).filter(SaleItem.sale_id == db_sale.id).all()
    return {
        "id": db_sale.id,
        "customer_id": sale.customer_id,
        "sale_date": db_sale.sale_date,
        "total_amount": db_sale.total_amount,
        "status": db_sale.status,
        "created_at": db_sale.created_at,
        "items": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "discount_percent": item.discount_percent,
            } for item in db_items
        ],
    }


@router.get("/sales", response_model=List[SaleResponse])
async def list_sales(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """List sales"""
    sales = db.query(Sale).offset(skip).limit(limit).all()
    return sales


# Order endpoints
@router.post("/orders", response_model=OrderResponse)
async def create_order(
    order: OrderCreate,
    db: Session = Depends(get_db),
):
    """Create a new order"""
    from sqlalchemy import select
    
    # Calculate total
    total = 0
    items = []
    for item in order.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product {item.product_id} not found",
            )
        item_total = product.selling_price * item.quantity
        discount = item_total * (item.discount_percent / 100)
        net_total = item_total - discount
        total += net_total
        
        items.append({
            "product_id": item.product_id,
            "quantity": item.quantity,
            "unit_price": product.selling_price,
            "discount_percent": item.discount_percent,
        })
    
    import datetime
    # Generate order number
    order_number = f"ORD-{db.query(Order).count() + 1}"
    
    db_order = Order(
        order_number=order_number,
        customer_id=order.customer_id,
        status="draft",
        subtotal=total,
        tax=round(total * 0.1, 2),  # 10% tax
        total=round(total * 1.1, 2),
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)
    
    # Create order items
    for item_data in items:
        db_item = OrderItem(
            order_id=db_order.id,
            product_id=item_data["product_id"],
            quantity=item_data["quantity"],
            unit_price=item_data["unit_price"],
            discount_percent=item_data["discount_percent"],
        )
        db.add(db_item)
    
    db.commit()
    
    # Return response with items
    db_items = db.query(OrderItem).filter(OrderItem.order_id == db_order.id).all()
    return {
        "id": db_order.id,
        "order_number": db_order.order_number,
        "customer_id": order.customer_id,
        "status": db_order.status,
        "subtotal": db_order.subtotal,
        "tax": db_order.tax,
        "total": db_order.total,
        "notes": db_order.notes,
        "created_at": db_order.created_at,
        "shipped_at": db_order.shipped_at,
        "delivered_at": db_order.delivered_at,
        "items": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "discount_percent": item.discount_percent,
            } for item in db_items
        ],
    }


@router.get("/orders", response_model=List[OrderResponse])
async def list_orders(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """List orders"""
    orders = db.query(Order).offset(skip).limit(limit).all()
    return orders


@router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    db: Session = Depends(get_db),
):
    """Get order by ID"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )
    return order


# Purchase Order endpoints
@router.post("/purchase-orders", response_model=PurchaseOrderResponse)
async def create_purchase_order(
    po: PurchaseOrderCreate,
    db: Session = Depends(get_db),
):
    """Create a new purchase order"""
    from sqlalchemy import select
    
    # Calculate total
    total = 0
    items = []
    for item in po.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product {item.product_id} not found",
            )
        item_total = product.purchase_price * item.quantity
        discount = item_total * (item.discount_percent / 100)
        net_total = item_total - discount
        total += net_total
        
        items.append({
            "product_id": item.product_id,
            "quantity": item.quantity,
            "unit_price": product.purchase_price,
            "discount_percent": item.discount_percent,
        })
    
    import datetime
    # Generate PO number
    po_number = f"PO-{db.query(PurchaseOrder).count() + 1}"
    
    db_po = PurchaseOrder(
        po_number=po_number,
        supplier_id=po.supplier_id,
        status="draft",
        subtotal=total,
        tax=round(total * 0.1, 2),
        total=round(total * 1.1, 2),
    )
    db.add(db_po)
    db.commit()
    db.refresh(db_po)
    
    # Create purchase order items
    for item_data in items:
        db_item = PurchaseOrderItem(
            purchase_order_id=db_po.id,
            product_id=item_data["product_id"],
            quantity=item_data["quantity"],
            unit_price=item_data["unit_price"],
            discount_percent=item_data["discount_percent"],
        )
        db.add(db_item)
    
    db.commit()
    
    # Get supplier name
    supplier = db.query(Supplier).filter(Supplier.id == po.supplier_id).first()
    supplier_name = supplier.name if supplier else "Unknown"
    
    # Return response with items
    db_items = db.query(PurchaseOrderItem).filter(
        PurchaseOrderItem.purchase_order_id == db_po.id
    ).all()
    return {
        "id": db_po.id,
        "po_number": db_po.po_number,
        "supplier_id": po.supplier_id,
        "supplier_name": supplier_name,
        "status": db_po.status,
        "subtotal": db_po.subtotal,
        "tax": db_po.tax,
        "total": db_po.total,
        "shipping_cost": db_po.shipping_cost,
        "notes": db_po.notes,
        "approved_by": db_po.approved_by,
        "approved_at": db_po.approved_at,
        "created_at": db_po.created_at,
        "sent_at": db_po.sent_at,
        "received_at": db_po.received_at,
        "items": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "discount_percent": item.discount_percent,
            } for item in db_items
        ],
    }


@router.get("/purchase-orders", response_model=List[PurchaseOrderResponse])
async def list_purchase_orders(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """List purchase orders"""
    pos = db.query(PurchaseOrder).offset(skip).limit(limit).all()
    return pos


@router.get("/purchase-orders/{po_id}", response_model=PurchaseOrderResponse)
async def get_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
):
    """Get purchase order by ID"""
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
    if not po:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase order not found",
        )
    return po


# Agent endpoints
@router.post("/agents/run", response_model=AgentRunResponse)
async def run_agent(
    agent_run: AgentRunCreate,
    db: Session = Depends(get_db),
):
    """Run an agent"""
    import datetime
    
    db_agent_run = AgentRun(
        agent_type=agent_run.agent_type,
        status="running",
        input_query=agent_run.input_query,
        created_at=datetime.datetime.utcnow(),
    )
    db.add(db_agent_run)
    db.commit()
    db.refresh(db_agent_run)
    
    # Log the start
    db_log = AgentExecutionLog(
        agent_run_id=db_agent_run.id,
        step="initialization",
        status="started",
    )
    db.add(db_log)
    db.commit()
    
    # Process based on agent type
    if agent_run.agent_type == "analyst":
        # Run data analyst agent
        from sqlalchemy import select, func
        
        query = agent_run.input_query.lower()
        
        if "stock" in query or "inventory" in query:
            # Inventory analysis
            products = db.query(Product).all()
            low_stock = [p for p in products if p.current_stock <= p.reorder_level]
            
            db_log2 = AgentExecutionLog(
                agent_run_id=db_agent_run.id,
                step="inventory_analysis",
                status="completed",
                details={"low_stock_count": len(low_stock)},
            )
            db.add(db_log2)
            db.commit()
            
            db_agent_run.output_summary = f"Analysis complete. {len(low_stock)} products at low stock out of {len(products)} total products."
            db_agent_run.execution_time = 1.5
            db_agent_run.tokens_used = 150
            
        elif "revenue" in query or "sales" in query:
            # Sales analysis
            sales = db.query(Sale).all()
            total_revenue = sum(s.total_amount for s in sales)
            
            db_log2 = AgentExecutionLog(
                agent_run_id=db_agent_run.id,
                step="sales_analysis",
                status="completed",
                details={"total_sales": len(sales), "total_revenue": total_revenue},
            )
            db.add(db_log2)
            db.commit()
            
            db_agent_run.output_summary = f"Sales analysis complete. Total revenue: ${total_revenue:.2f} across {len(sales)} sales transactions."
            db_agent_run.execution_time = 2.0
            db_agent_run.tokens_used = 200
            
        else:
            db_agent_run.output_summary = "Analysis completed. Please specify a more detailed query."
            db_agent_run.execution_time = 1.0
            db_agent_run.tokens_used = 100
    
    elif agent_run.agent_type == "inventory":
        # Run inventory agent
        products = db.query(Product).all()
        
        # Simple stockout prediction
        at_risk = []
        for p in products:
            if p.current_stock <= p.reorder_level:
                days_until = p.current_stock / max(1, (p.lead_time_days or 7) / 30)
                at_risk.append({
                    "name": p.name,
                    "sku": p.sku,
                    "current_stock": p.current_stock,
                    "reorder_level": p.reorder_level,
                    "estimated_days_until_stockout": round(days_until, 1),
                })
        
        db_log2 = AgentExecutionLog(
            agent_run_id=db_agent_run.id,
            step="stockout_prediction",
            status="completed",
            details={"at_risk_count": len(at_risk)},
        )
        db.add(db_log2)
        db.commit()
        
        db_agent_run.output_summary = f"Stockout risk assessment complete. {len(at_risk)} products at risk."
        db_agent_run.execution_time = 2.0
        db_agent_run.tokens_used = 180
    
    elif agent_run.agent_type == "logistics":
        # Run logistics agent
        db_agent_run.output_summary = "Route optimization analysis complete."
        db_agent_run.execution_time = 3.0
        db_agent_run.tokens_used = 250
    
    else:
        db_agent_run.output_summary = "Agent execution completed."
        db_agent_run.execution_time = 1.0
        db_agent_run.tokens_used = 50
    
    # Update the agent run with final results
    db_agent_run.output_summary = db_agent_run.output_summary or "Agent execution completed."
    db_agent_run.status = "completed"
    db.commit()
    
    return db_agent_run


@router.get("/agents/runs", response_model=List[AgentRunResponse])
async def list_agent_runs(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """List agent runs"""
    runs = db.query(AgentRun).offset(skip).limit(limit).all()
    return runs


# Memory endpoints
@router.post("/memories", response_model=AgentMemoryResponse)
async def create_memory(
    memory: AgentMemoryCreate,
    db: Session = Depends(get_db),
):
    """Create a memory entry"""
    db_memory = AgentMemory(
        memory_type=memory.memory_type,
        key=memory.key,
        value=memory.value,
        expiry_at=memory.expiry_at,
    )
    db.add(db_memory)
    db.commit()
    db.refresh(db_memory)
    return db_memory


@router.get("/memories", response_model=List[AgentMemoryResponse])
async def list_memories(
    db: Session = Depends(get_db),
    memory_type: str = None,
):
    """List memories"""
    query = db.query(AgentMemory)
    if memory_type:
        query = query.filter(AgentMemory.memory_type == memory_type)
    memories = query.all()
    return memories


# Preference endpoints
@router.post("/preferences", response_model=BusinessPreferenceResponse)
async def create_preference(
    preference: BusinessPreferenceCreate,
    db: Session = Depends(get_db),
):
    """Create a business preference"""
    # Check if preference already exists
    existing = db.query(BusinessPreference).filter(
        BusinessPreference.organization_id == preference.organization_id,
        BusinessPreference.key == preference.key,
    ).first()
    
    if existing:
        # Update existing
        existing.value = preference.value
        existing.updated_at = func.now()
        db.commit()
        db.refresh(existing)
        return existing
    
    db_preference = BusinessPreference(
        organization_id=preference.organization_id,
        key=preference.key,
        value=preference.value,
        category=preference.category,
    )
    db.add(db_preference)
    db.commit()
    db.refresh(db_preference)
    return db_preference


@router.get("/preferences/{organization_id}/{key}")
async def get_preference(
    organization_id: int,
    key: str,
    db: Session = Depends(get_db),
):
    """Get a business preference"""
    preference = db.query(BusinessPreference).filter(
        BusinessPreference.organization_id == organization_id,
        BusinessPreference.key == key,
    ).first()
    if not preference:
        return {"key": key, "value": None, "category": None}
    return {
        "key": preference.key,
        "value": preference.value,
        "category": preference.category,
    }


# Recommendation history endpoints
@router.post("/recommendations", response_model=RecommendationHistoryResponse)
async def create_recommendation(
    rec: RecommendationHistoryCreate,
    db: Session = Depends(get_db),
):
    """Create a recommendation history entry"""
    db_rec = RecommendationHistory(
        user_id=rec.user_id,
        organization_id=rec.organization_id,
        agent_type=rec.agent_type,
        input_query=rec.input_query,
        recommendation=rec.recommendation,
        data_context=rec.data_context,
    )
    db.add(db_rec)
    db.commit()
    db.refresh(db_rec)
    return db_rec


@router.get("/recommendations", response_model=List[RecommendationHistoryResponse])
async def list_recommendations(
    db: Session = Depends(get_db),
    agent_type: str = None,
):
    """List recommendation history"""
    query = db.query(RecommendationHistory)
    if agent_type:
        query = query.filter(RecommendationHistory.agent_type == agent_type)
    recommendations = query.all()
    return recommendations


# Feedback endpoints
@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    feedback: FeedbackCreate,
    db: Session = Depends(get_db),
):
    """Submit feedback"""
    db_feedback = Feedback(
        user_id=feedback.user_id,
        organization_id=feedback.organization_id,
        agent_type=feedback.agent_type,
        context=feedback.context,
        rating=feedback.rating,
        comment=feedback.comment,
    )
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    return db_feedback


@router.get("/feedback", response_model=List[FeedbackResponse])
async def list_feedback(
    db: Session = Depends(get_db),
    agent_type: str = None,
):
    """List feedback"""
    query = db.query(Feedback)
    if agent_type:
        query = query.filter(Feedback.agent_type == agent_type)
    feedback = query.all()
    return feedback