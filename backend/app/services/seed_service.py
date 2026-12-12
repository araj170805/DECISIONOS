from datetime import datetime, timedelta, timezone
import random
import uuid
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.security import ALL_ROLES
from app.models import (
    AgentMemory,
    AgentRun,
    ApprovalHistory,
    ApprovalRequest,
    BusinessPreference,
    Customer,
    Feedback,
    Inventory,
    InventoryMovement,
    Order,
    OrderItem,
    Organization,
    Product,
    ProductCategory,
    PurchaseOrder,
    PurchaseOrderItem,
    RecommendationHistory,
    Role,
    RoutePlan,
    Sale,
    SaleItem,
    Supplier,
    Warehouse,
)


ROLE_DESCRIPTIONS = {
    "SUPER_ADMIN": "Full platform administration across organizations.",
    "BUSINESS_ADMIN": "Organization and team management with full operational access.",
    "ANALYST": "Read business data and execute AI analytics queries.",
    "INVENTORY_MANAGER": "Manage inventory, forecasts, and restocking plans.",
    "LOGISTICS_MANAGER": "Manage warehouses, deliveries, and route optimization.",
    "APPROVER": "Review, approve, or reject purchase orders and automated actions.",
}


def ensure_default_roles(db: Session) -> dict[str, Role]:
    roles: dict[str, Role] = {}
    for role_name in ALL_ROLES:
        role = db.scalar(select(Role).where(Role.name == role_name))
        if not role:
            role = Role(name=role_name, description=ROLE_DESCRIPTIONS.get(role_name, ""))
            db.add(role)
            db.flush()
        roles[role_name] = role
    db.commit()
    return roles


def clear_demo_data(db: Session, organization_id: str) -> None:
    """Delete only records flagged is_demo=True for the given organization."""
    for model in (
        ApprovalHistory,
        ApprovalRequest,
        PurchaseOrderItem,
        PurchaseOrder,
        OrderItem,
        Order,
        SaleItem,
        Sale,
        InventoryMovement,
        Inventory,
        Product,
        ProductCategory,
        Customer,
        Supplier,
        Warehouse,
        RoutePlan,
    ):
        db.execute(
            delete(model).where(
                model.organization_id == organization_id,
                model.is_demo.is_(True),
            )
        )
    org = db.scalar(select(Organization).where(Organization.id == organization_id))
    if org:
        org.has_demo_data = False
    db.commit()


def seed_demo_organization(
    db: Session,
    organization_id: str,
    user_id: str | None = None,
    reset: bool = False,
) -> dict:
    org = db.scalar(select(Organization).where(Organization.id == organization_id))
    if not org:
        raise ValueError("Organization not found.")

    if reset:
        clear_demo_data(db, organization_id)
    elif org.has_demo_data:
        return {"status": "already_seeded", "organization_id": organization_id}

    rng = random.Random(42)
    now = datetime.now(timezone.utc)

    # 1. Categories
    cat_specs = [
        ("Electronics & Audio", "Consumer electronics, headphones, and smart devices"),
        ("Workstation Gear", "Ergonomic keyboards, docks, monitors, and stands"),
        ("Networking", "Enterprise routers, switches, and mesh Wi-Fi nodes"),
        ("Power & Accessories", "GaN chargers, UPS units, and braided cables"),
        ("Smart Home", "Connected sensors, lighting, and hubs"),
    ]
    categories: dict[str, ProductCategory] = {}
    for name, desc in cat_specs:
        cat = db.scalar(
            select(ProductCategory).where(
                ProductCategory.organization_id == organization_id,
                ProductCategory.name == name,
            )
        )
        if not cat:
            cat = ProductCategory(
                organization_id=organization_id,
                name=name,
                description=desc,
                is_demo=True,
            )
            db.add(cat)
            db.flush()
        categories[name] = cat

    # 2. Warehouses (Real US coordinates)
    wh_specs = [
        ("San Francisco Hub", "WH-SF01", "550 Townsend St", "San Francisco", "CA", 37.7715, -122.4027, 15000),
        ("Austin Fulfillment", "WH-AUS1", "3800 S Congress Ave", "Austin", "TX", 30.2266, -97.7634, 12000),
        ("Chicago Midwest DC", "WH-CHI1", "1100 W Cermak Rd", "Chicago", "IL", 41.8528, -87.6540, 18000),
    ]
    warehouses: list[Warehouse] = []
    for name, code, addr, city, state, lat, lng, cap in wh_specs:
        wh = Warehouse(
            organization_id=organization_id,
            name=name,
            code=code,
            address=addr,
            city=city,
            state=state,
            country="USA",
            latitude=lat,
            longitude=lng,
            capacity_units=cap,
            is_demo=True,
        )
        db.add(wh)
        db.flush()
        warehouses.append(wh)

    # 3. Suppliers
    sup_specs = [
        ("Pacific Micro Supply", "orders@pacificmicro.example", "+1-415-555-0140", "2100 Harbor Blvd", "Oakland", 37.7955, -122.2792, 5, 0.97),
        ("Apex Hardware Corp", "supply@apexhw.example", "+1-512-555-0188", "900 Tech Ridge Pkwy", "Austin", 30.3996, -97.6695, 7, 0.94),
        ("NorthStar Logistics Supply", "b2b@northstar.example", "+1-312-555-0122", "420 N Wabash Ave", "Chicago", 41.8902, -87.6266, 9, 0.91),
    ]
    suppliers: list[Supplier] = []
    for name, email, phone, addr, city, lat, lng, lt, rel in sup_specs:
        sup = Supplier(
            organization_id=organization_id,
            name=name,
            contact_email=email,
            phone=phone,
            address=addr,
            city=city,
            latitude=lat,
            longitude=lng,
            default_lead_time_days=lt,
            reliability_score=rel,
            is_demo=True,
        )
        db.add(sup)
        db.flush()
        suppliers.append(sup)

    # 4. Products (mix of Critical, High, Medium, Low, Out-of-Stock, Overstocked)
    product_specs = [
        ("ProNoise ANC Headphones", "SKU-EL-101", "Electronics & Audio", 0, 0, 118.0, 249.0, 18, 45, 5, 11.5),
        ("USB-C Thunderbolt 4 Dock", "SKU-WG-202", "Workstation Gear", 1, 0, 88.0, 199.0, 22, 40, 6, 8.2),
        ("Wi-Fi 6E Mesh Router Pack", "SKU-NW-303", "Networking", 2, 1, 145.0, 299.0, 0, 30, 7, 5.4),
        ("140W GaN Fast Charger", "SKU-PA-404", "Power & Accessories", 0, 0, 24.0, 69.0, 42, 60, 5, 14.0),
        ("Mechanical Tactile Keyboard", "SKU-WG-205", "Workstation Gear", 1, 0, 62.0, 149.0, 110, 35, 7, 4.8),
        ("4K UltraSharp Webcam", "SKU-EL-106", "Electronics & Audio", 0, 2, 54.0, 129.0, 95, 30, 6, 4.0),
        ("Managed 24-Port PoE Switch", "SKU-NW-307", "Networking", 2, 2, 210.0, 449.0, 24, 15, 9, 2.2),
        ("Smart Air Quality Sensor", "SKU-SH-508", "Smart Home", 1, 1, 31.0, 79.0, 420, 40, 7, 2.5),  # overstocked
        ("Ergonomic Aluminum Stand", "SKU-WG-209", "Workstation Gear", 1, 0, 19.0, 55.0, 58, 30, 5, 6.1),
        ("1500VA Sinewave UPS", "SKU-PA-410", "Power & Accessories", 2, 1, 112.0, 239.0, 16, 25, 8, 3.6),
    ]
    products: list[Product] = []
    daily_rates: dict[str, float] = {}
    for name, sku, cat_name, sup_idx, wh_idx, cost, price, stock, reorder, lt, rate in product_specs:
        prod = Product(
            organization_id=organization_id,
            category_id=categories[cat_name].id,
            supplier_id=suppliers[sup_idx].id,
            warehouse_id=warehouses[wh_idx].id,
            name=name,
            sku=sku,
            description=f"Demo retail SKU: {name}",
            purchase_price=cost,
            selling_price=price,
            reorder_level=reorder,
            lead_time_days=lt,
            is_demo=True,
        )
        db.add(prod)
        db.flush()
        products.append(prod)
        daily_rates[prod.id] = rate

        inv = Inventory(
            organization_id=organization_id,
            product_id=prod.id,
            warehouse_id=warehouses[wh_idx].id,
            quantity_on_hand=stock,
            reserved_quantity=min(stock, rng.randint(1, 5)) if stock > 0 else 0,
            max_stock_level=300,
            is_demo=True,
        )
        db.add(inv)
        db.add(
            InventoryMovement(
                organization_id=organization_id,
                product_id=prod.id,
                warehouse_id=warehouses[wh_idx].id,
                movement_type="IN",
                quantity_change=stock + 40,
                reference_type="DEMO_SEED",
                notes="Initial demo stock allocation",
                is_demo=True,
                created_at=now - timedelta(days=45),
            )
        )

    # 5. Customers (Real Bay Area coordinates for SF Hub route optimization)
    cust_specs = [
        ("BayTech Retail Oakland", "buying@baytech.example", "B2B", "1440 Broadway", "Oakland", 37.8044, -122.2712),
        ("Silicon Valley Depot", "ops@svdepot.example", "Enterprise", "201 S Market St", "San Jose", 37.3330, -121.8899),
        ("Peninsula Electronics", "orders@peninsula.example", "Retail", "450 University Ave", "Palo Alto", 37.4472, -122.1604),
        ("East Bay Gadgets", "supply@eastbay.example", "Retail", "2150 Shattuck Ave", "Berkeley", 37.8702, -122.2681),
        ("Fremont Tech Hub", "hub@fremonttech.example", "B2B", "39100 Paseo Padre Pkwy", "Fremont", 37.5501, -121.9808),
        ("Marin Smart Living", "orders@marinsmart.example", "Retail", "1000 Fourth St", "San Rafael", 37.9735, -122.5311),
    ]
    customers: list[Customer] = []
    for name, email, seg, addr, city, lat, lng in cust_specs:
        cust = Customer(
            organization_id=organization_id,
            name=name,
            email=email,
            segment=seg,
            address=addr,
            city=city,
            latitude=lat,
            longitude=lng,
            is_demo=True,
        )
        db.add(cust)
        db.flush()
        customers.append(cust)

    # 6. Historical 45-day daily sales (batch-constructed with pre-assigned UUIDs for fast single-flush insert)
    sale_counter = 1000
    sales_batch: list[Sale] = []
    sale_items_batch: list[SaleItem] = []
    wh_products_map: dict[str, list[Product]] = {}
    for p in products:
        if p.warehouse_id:
            wh_products_map.setdefault(p.warehouse_id, []).append(p)

    for day_offset in range(44, -1, -1):
        sale_dt = (now - timedelta(days=day_offset)).replace(hour=14, minute=0, second=0, microsecond=0)
        trend_boost = 1.18 if day_offset < 14 else 1.0
        for wh in warehouses:
            wh_prods = wh_products_map.get(wh.id, [])
            if not wh_prods:
                continue
            sale_counter += 1
            cust = rng.choice(customers)
            sale_id = str(uuid.uuid4())

            total_amt = 0.0
            total_cst = 0.0
            for prod in wh_prods:
                base_rate = daily_rates[prod.id]
                qty = max(0, int(round(base_rate * trend_boost * rng.uniform(0.65, 1.35))))
                if day_offset in (10, 11) and prod.sku == "SKU-EL-101":
                    qty += 5
                if qty == 0:
                    continue
                line_total = round(qty * prod.selling_price, 2)
                line_cost = round(qty * prod.purchase_price, 2)
                sale_items_batch.append(
                    SaleItem(
                        id=str(uuid.uuid4()),
                        organization_id=organization_id,
                        sale_id=sale_id,
                        product_id=prod.id,
                        quantity=qty,
                        unit_price=prod.selling_price,
                        unit_cost=prod.purchase_price,
                        line_total=line_total,
                        is_demo=True,
                    )
                )
                total_amt += line_total
                total_cst += line_cost

            sales_batch.append(
                Sale(
                    id=sale_id,
                    organization_id=organization_id,
                    warehouse_id=wh.id,
                    customer_id=cust.id,
                    sale_number=f"SALE-DEMO-{sale_counter}",
                    sale_date=sale_dt,
                    total_amount=round(total_amt, 2),
                    total_cost=round(total_cst, 2),
                    channel=rng.choice(["Online", "B2B Direct", "Retail POS"]),
                    is_demo=True,
                )
            )
    db.add_all(sales_batch)
    db.flush()
    db.add_all(sale_items_batch)

    # 7. Active Customer Delivery Orders (for Logistics route planning)
    for idx, cust in enumerate(customers):
        prod = products[idx % len(products)]
        qty = rng.randint(5, 25)
        order = Order(
            organization_id=organization_id,
            customer_id=cust.id,
            warehouse_id=warehouses[0].id,
            order_number=f"ORD-DEMO-{2001 + idx}",
            status="Processing" if idx < 4 else "Pending",
            delivery_address=f"{cust.address}, {cust.city}, CA",
            delivery_lat=cust.latitude,
            delivery_lng=cust.longitude,
            total_amount=round(qty * prod.selling_price, 2),
            order_date=now - timedelta(hours=idx * 5),
            is_demo=True,
        )
        db.add(order)
        db.flush()
        db.add(
            OrderItem(
                organization_id=organization_id,
                order_id=order.id,
                product_id=prod.id,
                quantity=qty,
                unit_price=prod.selling_price,
                is_demo=True,
            )
        )

    # 8. Sample Purchase Orders & Approval Request
    po_pending = PurchaseOrder(
        organization_id=organization_id,
        po_number="PO-DEMO-5001",
        supplier_id=suppliers[0].id,
        warehouse_id=warehouses[0].id,
        created_by=user_id,
        status="Pending Approval",
        subtotal=round(120 * products[0].purchase_price + 100 * products[3].purchase_price, 2),
        tax_rate=org.tax_rate,
        tax_amount=round((120 * products[0].purchase_price + 100 * products[3].purchase_price) * org.tax_rate, 2),
        total_amount=round((120 * products[0].purchase_price + 100 * products[3].purchase_price) * (1 + org.tax_rate), 2),
        ai_generated=True,
        ai_rationale="ProNoise ANC Headphones and 140W GaN Fast Charger are projected to stock out within 3 days based on 14-day sales velocity.",
        notes="Demo AI-drafted purchase order awaiting human approval.",
        is_demo=True,
    )
    db.add(po_pending)
    db.flush()
    db.add(
        PurchaseOrderItem(
            organization_id=organization_id,
            purchase_order_id=po_pending.id,
            product_id=products[0].id,
            quantity=120,
            unit_cost=products[0].purchase_price,
            line_total=round(120 * products[0].purchase_price, 2),
            is_demo=True,
        )
    )
    db.add(
        PurchaseOrderItem(
            organization_id=organization_id,
            purchase_order_id=po_pending.id,
            product_id=products[3].id,
            quantity=100,
            unit_cost=products[3].purchase_price,
            line_total=round(100 * products[3].purchase_price, 2),
            is_demo=True,
        )
    )
    ap_req = ApprovalRequest(
        organization_id=organization_id,
        entity_type="PURCHASE_ORDER",
        entity_id=po_pending.id,
        requested_by=user_id,
        status="PENDING",
        summary=f"Approve {po_pending.po_number} (${po_pending.total_amount:,.2f}) to Pacific Micro Supply",
        payload_snapshot={"po_number": po_pending.po_number, "total_amount": po_pending.total_amount},
    )
    db.add(ap_req)
    db.flush()
    db.add(
        ApprovalHistory(
            organization_id=organization_id,
            approval_request_id=ap_req.id,
            actor_user_id=user_id,
            action="SUBMITTED",
            comment="Drafted by Inventory Agent and submitted for approval.",
        )
    )

    # 9. Initial default preference if missing
    existing_pref = db.scalar(
        select(BusinessPreference).where(
            BusinessPreference.organization_id == organization_id,
            BusinessPreference.pref_key == "safety_stock_days",
        )
    )
    if not existing_pref:
        db.add(
            BusinessPreference(
                organization_id=organization_id,
                category="inventory",
                pref_key="safety_stock_days",
                pref_value="5",
                description="Default safety stock buffer in days before manager feedback.",
                is_active=True,
            )
        )

    org.has_demo_data = True
    db.commit()
    return {
        "status": "seeded",
        "organization_id": organization_id,
        "products": len(products),
        "warehouses": len(warehouses),
        "suppliers": len(suppliers),
        "customers": len(customers),
    }
