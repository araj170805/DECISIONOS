from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    ROLE_ANALYST,
    ROLE_INVENTORY_MANAGER,
    ROLE_LOGISTICS_MANAGER,
    CurrentContext,
    get_current_context,
    require_roles,
)
from app.models import (
    Inventory,
    InventoryMovement,
    Product,
    ProductCategory,
    Sale,
    SaleItem,
    Supplier,
    Warehouse,
)
from app.schemas.business import (
    InventoryMovementOut,
    ProductCreate,
    ProductOut,
    ProductUpdate,
    StockAdjustmentRequest,
    SupplierCreate,
    SupplierOut,
    WarehouseCreate,
    WarehouseOut,
)
from app.services.forecasting_service import compute_product_forecast

router = APIRouter(prefix="/api/inventory", tags=["Inventory & Products"])


def _compute_stock_status(qty: int, reorder_level: int, max_level: int = 300) -> str:
    if qty <= 0:
        return "Out of Stock"
    if qty <= reorder_level:
        return "Low Stock"
    if qty > max_level:
        return "Overstocked"
    return "Healthy"


def _product_to_out(db: Session, prod: Product) -> ProductOut:
    inv_records = db.scalars(
        select(Inventory).where(
            Inventory.organization_id == prod.organization_id,
            Inventory.product_id == prod.id,
        )
    ).all()
    total_stock = sum(i.quantity_on_hand for i in inv_records)
    max_level = max([i.max_stock_level for i in inv_records], default=300)

    cat = db.scalar(select(ProductCategory).where(ProductCategory.id == prod.category_id)) if prod.category_id else None
    sup = db.scalar(select(Supplier).where(Supplier.id == prod.supplier_id)) if prod.supplier_id else None
    wh = db.scalar(select(Warehouse).where(Warehouse.id == prod.warehouse_id)) if prod.warehouse_id else None

    return ProductOut(
        id=prod.id,
        name=prod.name,
        sku=prod.sku,
        description=prod.description,
        category_id=prod.category_id,
        category_name=cat.name if cat else "Uncategorized",
        supplier_id=prod.supplier_id,
        supplier_name=sup.name if sup else "Unassigned",
        warehouse_id=prod.warehouse_id,
        warehouse_name=wh.name if wh else "Unassigned",
        purchase_price=prod.purchase_price,
        selling_price=prod.selling_price,
        current_stock=total_stock,
        reorder_level=prod.reorder_level,
        lead_time_days=prod.lead_time_days,
        stock_value=round(total_stock * prod.purchase_price, 2),
        stock_status=_compute_stock_status(total_stock, prod.reorder_level, max_level),
        is_demo=prod.is_demo,
        created_at=prod.created_at,
    )


@router.get("/products")
def list_products(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    search: str | None = None,
    category_id: str | None = None,
    warehouse_id: str | None = None,
    stock_status: str | None = None,
    sort_by: str = Query(default="created_at"),
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(Product).where(Product.organization_id == ctx.organization_id)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where((Product.name.ilike(pattern)) | (Product.sku.ilike(pattern)))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if warehouse_id:
        stmt = stmt.where(Product.warehouse_id == warehouse_id)

    all_prods = db.scalars(stmt).all()
    if not all_prods:
        return {
            "items": [],
            "total": 0,
            "page": page,
            "page_size": page_size,
            "summary": {
                "total_products": 0,
                "total_stock_value": 0.0,
                "low_stock_count": 0,
                "out_of_stock_count": 0,
                "overstocked_count": 0,
                "healthy_count": 0,
            },
        }

    # Bulk preload related lookups (O(1) DB round-trips)
    inv_all = db.scalars(select(Inventory).where(Inventory.organization_id == ctx.organization_id)).all()
    stock_by_prod: dict[str, int] = {}
    max_by_prod: dict[str, int] = {}
    for i in inv_all:
        stock_by_prod[i.product_id] = stock_by_prod.get(i.product_id, 0) + i.quantity_on_hand
        max_by_prod[i.product_id] = max(max_by_prod.get(i.product_id, 300), i.max_stock_level)

    cats = {c.id: c.name for c in db.scalars(select(ProductCategory).where(ProductCategory.organization_id == ctx.organization_id)).all()}
    sups = {s.id: s.name for s in db.scalars(select(Supplier).where(Supplier.organization_id == ctx.organization_id)).all()}
    whs = {w.id: w.name for w in db.scalars(select(Warehouse).where(Warehouse.organization_id == ctx.organization_id)).all()}

    items = []
    for p in all_prods:
        total_stock = stock_by_prod.get(p.id, 0)
        max_level = max_by_prod.get(p.id, 300)
        items.append(
            ProductOut(
                id=p.id,
                name=p.name,
                sku=p.sku,
                description=p.description,
                category_id=p.category_id,
                category_name=cats.get(p.category_id or "", "Uncategorized"),
                supplier_id=p.supplier_id,
                supplier_name=sups.get(p.supplier_id or "", "Unassigned"),
                warehouse_id=p.warehouse_id,
                warehouse_name=whs.get(p.warehouse_id or "", "Unassigned"),
                purchase_price=p.purchase_price,
                selling_price=p.selling_price,
                current_stock=total_stock,
                reorder_level=p.reorder_level,
                lead_time_days=p.lead_time_days,
                stock_value=round(total_stock * p.purchase_price, 2),
                stock_status=_compute_stock_status(total_stock, p.reorder_level, max_level),
                is_demo=p.is_demo,
                created_at=p.created_at,
            )
        )

    if stock_status:
        items = [i for i in items if i.stock_status.lower() == stock_status.lower()]

    reverse = sort_dir == "desc"
    if sort_by in ("name", "sku", "purchase_price", "selling_price", "current_stock", "stock_value", "created_at"):
        items.sort(key=lambda x: getattr(x, sort_by), reverse=reverse)

    total = len(items)
    start = (page - 1) * page_size
    paged = items[start : start + page_size]

    summary = {
        "total_products": total,
        "total_stock_value": round(sum(i.stock_value for i in items), 2),
        "low_stock_count": sum(1 for i in items if i.stock_status == "Low Stock"),
        "out_of_stock_count": sum(1 for i in items if i.stock_status == "Out of Stock"),
        "overstocked_count": sum(1 for i in items if i.stock_status == "Overstocked"),
        "healthy_count": sum(1 for i in items if i.stock_status == "Healthy"),
    }

    return {
        "items": paged,
        "total": total,
        "page": page,
        "page_size": page_size,
        "summary": summary,
    }


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    existing_sku = db.scalar(
        select(Product).where(
            Product.organization_id == ctx.organization_id,
            Product.sku == payload.sku.strip(),
        )
    )
    if existing_sku:
        raise HTTPException(status_code=409, detail=f"SKU '{payload.sku}' already exists in this organization.")

    cat = db.scalar(
        select(ProductCategory).where(
            ProductCategory.organization_id == ctx.organization_id,
            ProductCategory.name == payload.category_name.strip(),
        )
    )
    if not cat:
        cat = ProductCategory(organization_id=ctx.organization_id, name=payload.category_name.strip())
        db.add(cat)
        db.flush()

    wh_id = payload.warehouse_id
    if not wh_id:
        default_wh = db.scalar(select(Warehouse).where(Warehouse.organization_id == ctx.organization_id))
        if not default_wh:
            default_wh = Warehouse(
                organization_id=ctx.organization_id,
                name="Primary Warehouse",
                code="WH-MAIN",
                city="San Francisco",
                state="CA",
                latitude=37.7749,
                longitude=-122.4194,
            )
            db.add(default_wh)
            db.flush()
        wh_id = default_wh.id
    else:
        wh = db.scalar(select(Warehouse).where(Warehouse.id == wh_id, Warehouse.organization_id == ctx.organization_id))
        if not wh:
            raise HTTPException(status_code=404, detail="Warehouse not found.")

    if payload.supplier_id:
        sup = db.scalar(select(Supplier).where(Supplier.id == payload.supplier_id, Supplier.organization_id == ctx.organization_id))
        if not sup:
            raise HTTPException(status_code=404, detail="Supplier not found.")

    prod = Product(
        organization_id=ctx.organization_id,
        category_id=cat.id,
        supplier_id=payload.supplier_id,
        warehouse_id=wh_id,
        name=payload.name.strip(),
        sku=payload.sku.strip(),
        description=payload.description,
        purchase_price=payload.purchase_price,
        selling_price=payload.selling_price,
        reorder_level=payload.reorder_level,
        lead_time_days=payload.lead_time_days,
        is_demo=False,
    )
    db.add(prod)
    db.flush()

    inv = Inventory(
        organization_id=ctx.organization_id,
        product_id=prod.id,
        warehouse_id=wh_id,
        quantity_on_hand=payload.current_stock,
        is_demo=False,
    )
    db.add(inv)
    if payload.current_stock > 0:
        db.add(
            InventoryMovement(
                organization_id=ctx.organization_id,
                product_id=prod.id,
                warehouse_id=wh_id,
                movement_type="IN",
                quantity_change=payload.current_stock,
                reference_type="INITIAL_STOCK",
                notes="Initial stock recorded on product creation",
                is_demo=False,
            )
        )
    db.commit()
    db.refresh(prod)
    return _product_to_out(db, prod)


@router.get("/products/{product_id}")
def get_product_detail(
    product_id: str,
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    prod = db.scalar(
        select(Product).where(Product.id == product_id, Product.organization_id == ctx.organization_id)
    )
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")

    product_out = _product_to_out(db, prod)
    forecast = compute_product_forecast(db, ctx.organization_id, prod)

    movements = db.execute(
        select(InventoryMovement, Warehouse.name)
        .join(Warehouse, InventoryMovement.warehouse_id == Warehouse.id)
        .where(
            InventoryMovement.organization_id == ctx.organization_id,
            InventoryMovement.product_id == prod.id,
        )
        .order_by(desc(InventoryMovement.created_at))
        .limit(30)
    ).all()

    sales_trend_rows = db.execute(
        select(func.date(Sale.sale_date).label("day"), func.sum(SaleItem.quantity).label("units"), func.sum(SaleItem.line_total).label("revenue"))
        .join(Sale, SaleItem.sale_id == Sale.id)
        .where(
            SaleItem.organization_id == ctx.organization_id,
            SaleItem.product_id == prod.id,
        )
        .group_by("day")
        .order_by("day")
    ).all()

    supplier = (
        db.scalar(select(Supplier).where(Supplier.id == prod.supplier_id, Supplier.organization_id == ctx.organization_id))
        if prod.supplier_id
        else None
    )

    return {
        "product": product_out,
        "forecast": forecast,
        "supplier": (
            {
                "id": supplier.id,
                "name": supplier.name,
                "contact_email": supplier.contact_email,
                "phone": supplier.phone,
                "city": supplier.city,
                "default_lead_time_days": supplier.default_lead_time_days,
                "reliability_score": supplier.reliability_score,
            }
            if supplier
            else None
        ),
        "movements": [
            {
                "id": m.id,
                "warehouse_name": wh_name,
                "movement_type": m.movement_type,
                "quantity_change": m.quantity_change,
                "reference_type": m.reference_type,
                "notes": m.notes,
                "created_at": m.created_at,
            }
            for m, wh_name in movements
        ],
        "demand_trend": [
            {"date": str(r.day), "units": int(r.units or 0), "revenue": round(float(r.revenue or 0), 2)}
            for r in sales_trend_rows
        ],
    }


@router.patch("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: str,
    payload: ProductUpdate,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    prod = db.scalar(
        select(Product).where(Product.id == product_id, Product.organization_id == ctx.organization_id)
    )
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")

    if payload.name is not None:
        prod.name = payload.name.strip()
    if payload.description is not None:
        prod.description = payload.description
    if payload.purchase_price is not None:
        prod.purchase_price = payload.purchase_price
    if payload.selling_price is not None:
        prod.selling_price = payload.selling_price
    if payload.reorder_level is not None:
        prod.reorder_level = payload.reorder_level
    if payload.lead_time_days is not None:
        prod.lead_time_days = payload.lead_time_days
    if payload.supplier_id is not None:
        prod.supplier_id = payload.supplier_id
    if payload.warehouse_id is not None:
        prod.warehouse_id = payload.warehouse_id
    if payload.category_name is not None:
        cat = db.scalar(
            select(ProductCategory).where(
                ProductCategory.organization_id == ctx.organization_id,
                ProductCategory.name == payload.category_name.strip(),
            )
        )
        if not cat:
            cat = ProductCategory(organization_id=ctx.organization_id, name=payload.category_name.strip())
            db.add(cat)
            db.flush()
        prod.category_id = cat.id

    if payload.current_stock is not None and prod.warehouse_id:
        inv = db.scalar(
            select(Inventory).where(
                Inventory.organization_id == ctx.organization_id,
                Inventory.product_id == prod.id,
                Inventory.warehouse_id == prod.warehouse_id,
            )
        )
        if inv:
            diff = payload.current_stock - inv.quantity_on_hand
            inv.quantity_on_hand = payload.current_stock
            if diff != 0:
                db.add(
                    InventoryMovement(
                        organization_id=ctx.organization_id,
                        product_id=prod.id,
                        warehouse_id=prod.warehouse_id,
                        movement_type="ADJUSTMENT",
                        quantity_change=diff,
                        reference_type="PRODUCT_EDIT",
                        notes="Stock updated via product edit",
                    )
                )

    db.commit()
    db.refresh(prod)
    return _product_to_out(db, prod)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: str,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    prod = db.scalar(
        select(Product).where(Product.id == product_id, Product.organization_id == ctx.organization_id)
    )
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")
    db.delete(prod)
    db.commit()
    return None


@router.post("/adjust")
def adjust_stock(
    payload: StockAdjustmentRequest,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    if payload.quantity_change == 0:
        raise HTTPException(status_code=400, detail="Quantity change must be non-zero.")
    prod = db.scalar(
        select(Product).where(Product.id == payload.product_id, Product.organization_id == ctx.organization_id)
    )
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")
    wh_id = payload.warehouse_id or prod.warehouse_id
    if not wh_id:
        raise HTTPException(status_code=400, detail="Warehouse ID required.")

    inv = db.scalar(
        select(Inventory).where(
            Inventory.organization_id == ctx.organization_id,
            Inventory.product_id == prod.id,
            Inventory.warehouse_id == wh_id,
        )
    )
    current_qty = inv.quantity_on_hand if inv else 0
    new_qty = current_qty + payload.quantity_change
    if new_qty < 0:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient stock for adjustment (current: {current_qty}, requested delta: {payload.quantity_change}).",
        )
    if not inv:
        inv = Inventory(
            organization_id=ctx.organization_id,
            product_id=prod.id,
            warehouse_id=wh_id,
            quantity_on_hand=new_qty,
        )
        db.add(inv)
    else:
        inv.quantity_on_hand = new_qty

    db.add(
        InventoryMovement(
            organization_id=ctx.organization_id,
            product_id=prod.id,
            warehouse_id=wh_id,
            movement_type=payload.movement_type,
            quantity_change=payload.quantity_change,
            reference_type="MANUAL_ADJUSTMENT",
            notes=payload.notes,
        )
    )
    db.commit()
    return {"product_id": prod.id, "new_quantity": inv.quantity_on_hand}


@router.get("/movements", response_model=list[InventoryMovementOut])
def list_movements(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(InventoryMovement, Product.name, Product.sku, Warehouse.name)
        .join(Product, InventoryMovement.product_id == Product.id)
        .join(Warehouse, InventoryMovement.warehouse_id == Warehouse.id)
        .where(InventoryMovement.organization_id == ctx.organization_id)
        .order_by(desc(InventoryMovement.created_at))
        .limit(limit)
    ).all()
    return [
        InventoryMovementOut(
            id=m.id,
            product_id=m.product_id,
            product_name=pname,
            sku=sku,
            warehouse_name=wh_name,
            movement_type=m.movement_type,
            quantity_change=m.quantity_change,
            reference_type=m.reference_type,
            notes=m.notes,
            is_demo=m.is_demo,
            created_at=m.created_at,
        )
        for m, pname, sku, wh_name in rows
    ]


@router.get("/categories")
def list_categories(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    cats = db.scalars(
        select(ProductCategory).where(ProductCategory.organization_id == ctx.organization_id)
    ).all()
    return [{"id": c.id, "name": c.name, "description": c.description} for c in cats]


@router.get("/warehouses", response_model=list[WarehouseOut])
def list_warehouses(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Warehouse).where(Warehouse.organization_id == ctx.organization_id)
    ).all()


@router.post("/warehouses", response_model=WarehouseOut, status_code=status.HTTP_201_CREATED)
def create_warehouse(
    payload: WarehouseCreate,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER, ROLE_LOGISTICS_MANAGER))],
    db: Session = Depends(get_db),
):
    wh = Warehouse(
        organization_id=ctx.organization_id,
        **payload.model_dump(),
        is_demo=False,
    )
    db.add(wh)
    db.commit()
    db.refresh(wh)
    return wh


@router.get("/suppliers", response_model=list[SupplierOut])
def list_suppliers(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Supplier).where(Supplier.organization_id == ctx.organization_id)
    ).all()


@router.post("/suppliers", response_model=SupplierOut, status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    db: Session = Depends(get_db),
):
    sup = Supplier(
        organization_id=ctx.organization_id,
        **payload.model_dump(),
        is_demo=False,
    )
    db.add(sup)
    db.commit()
    db.refresh(sup)
    return sup
