import io
import json
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    DataImportJob,
    Inventory,
    InventoryMovement,
    Product,
    ProductCategory,
    Supplier,
    Warehouse,
)


def parse_tabular_file(filename: str, content: bytes) -> pd.DataFrame:
    lower = filename.lower()
    if lower.endswith(".csv"):
        return pd.read_csv(io.BytesIO(content))
    if lower.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(content))
    raise ValueError("Unsupported file type. Please upload a .csv or .xlsx file.")


def preview_upload(filename: str, content: bytes) -> dict:
    df = parse_tabular_file(filename, content)
    df = df.where(pd.notnull(df), None)
    return {
        "filename": filename,
        "columns": list(df.columns),
        "total_rows": int(len(df)),
        "preview_rows": df.head(10).to_dict(orient="records"),
    }


def import_products_dataframe(
    db: Session,
    organization_id: str,
    user_id: str,
    filename: str,
    df: pd.DataFrame,
    column_mapping: dict[str, str],
) -> DataImportJob:
    """
    column_mapping maps target field -> uploaded column name.
    Supported target fields: name, sku, category, purchase_price, selling_price,
    current_stock, reorder_level, lead_time_days, warehouse, supplier, description
    """
    errors: list[dict] = []
    imported = 0
    skipped = 0

    default_wh = db.scalar(select(Warehouse).where(Warehouse.organization_id == organization_id))
    if not default_wh:
        default_wh = Warehouse(
            organization_id=organization_id,
            name="Primary Warehouse",
            code="WH-MAIN",
            city="San Francisco",
            state="CA",
            latitude=37.7749,
            longitude=-122.4194,
        )
        db.add(default_wh)
        db.flush()

    seen_skus_in_file: set[str] = set()

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # 1-indexed + header
        try:
            def get_val(field: str, default=None):
                col = column_mapping.get(field)
                if not col or col not in df.columns:
                    return default
                val = row[col]
                if pd.isna(val):
                    return default
                return val

            name = str(get_val("name", "") or "").strip()
            sku = str(get_val("sku", "") or "").strip()
            if not name or not sku:
                errors.append({"row": row_num, "error": "Missing required 'name' or 'sku'."})
                continue

            if sku in seen_skus_in_file:
                skipped += 1
                errors.append({"row": row_num, "sku": sku, "error": "Duplicate SKU inside uploaded file."})
                continue
            seen_skus_in_file.add(sku)

            existing = db.scalar(
                select(Product).where(Product.organization_id == organization_id, Product.sku == sku)
            )
            if existing:
                skipped += 1
                continue

            purchase_price = float(get_val("purchase_price", 0.0) or 0.0)
            selling_price = float(get_val("selling_price", 0.0) or 0.0)
            current_stock = int(float(get_val("current_stock", 0) or 0))
            reorder_level = int(float(get_val("reorder_level", 20) or 20))
            lead_time_days = int(float(get_val("lead_time_days", 7) or 7))
            if purchase_price < 0 or selling_price < 0 or current_stock < 0:
                errors.append({"row": row_num, "sku": sku, "error": "Prices and stock must be non-negative."})
                continue

            cat_name = str(get_val("category", "General") or "General").strip()
            cat = db.scalar(
                select(ProductCategory).where(
                    ProductCategory.organization_id == organization_id,
                    ProductCategory.name == cat_name,
                )
            )
            if not cat:
                cat = ProductCategory(organization_id=organization_id, name=cat_name)
                db.add(cat)
                db.flush()

            wh_name = str(get_val("warehouse", "") or "").strip()
            wh = default_wh
            if wh_name:
                found_wh = db.scalar(
                    select(Warehouse).where(
                        Warehouse.organization_id == organization_id,
                        Warehouse.name == wh_name,
                    )
                )
                if found_wh:
                    wh = found_wh

            sup_name = str(get_val("supplier", "") or "").strip()
            sup_id = None
            if sup_name:
                sup = db.scalar(
                    select(Supplier).where(
                        Supplier.organization_id == organization_id,
                        Supplier.name == sup_name,
                    )
                )
                if not sup:
                    sup = Supplier(organization_id=organization_id, name=sup_name)
                    db.add(sup)
                    db.flush()
                sup_id = sup.id

            prod = Product(
                organization_id=organization_id,
                category_id=cat.id,
                supplier_id=sup_id,
                warehouse_id=wh.id,
                name=name,
                sku=sku,
                description=str(get_val("description", "") or ""),
                purchase_price=purchase_price,
                selling_price=selling_price,
                reorder_level=reorder_level,
                lead_time_days=max(1, lead_time_days),
                is_demo=False,
            )
            db.add(prod)
            db.flush()

            db.add(
                Inventory(
                    organization_id=organization_id,
                    product_id=prod.id,
                    warehouse_id=wh.id,
                    quantity_on_hand=current_stock,
                    is_demo=False,
                )
            )
            if current_stock > 0:
                db.add(
                    InventoryMovement(
                        organization_id=organization_id,
                        product_id=prod.id,
                        warehouse_id=wh.id,
                        movement_type="IN",
                        quantity_change=current_stock,
                        reference_type="CSV_IMPORT",
                        notes=f"Imported from {filename}",
                    )
                )
            imported += 1
        except Exception as exc:
            errors.append({"row": row_num, "error": str(exc)})

    job = DataImportJob(
        organization_id=organization_id,
        uploaded_by=user_id,
        filename=filename,
        target_entity="products",
        total_rows=int(len(df)),
        imported_rows=imported,
        skipped_duplicates=skipped,
        error_count=len(errors),
        errors_json=errors[:100],
        status="COMPLETED_WITH_ERRORS" if errors else "COMPLETED",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job
