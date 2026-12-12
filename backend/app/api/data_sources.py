import json
from typing import Annotated
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ROLE_INVENTORY_MANAGER, CurrentContext, get_current_context, require_roles
from app.models import DataImportJob, Organization
from app.services.import_service import import_products_dataframe, parse_tabular_file, preview_upload
from app.services.seed_service import clear_demo_data, seed_demo_organization

router = APIRouter(prefix="/api/data-sources", tags=["Data Sources & Imports"])


@router.get("/status")
def get_data_sources_status(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    org = db.scalar(select(Organization).where(Organization.id == ctx.organization_id))
    jobs = db.scalars(
        select(DataImportJob)
        .where(DataImportJob.organization_id == ctx.organization_id)
        .order_by(desc(DataImportJob.created_at))
        .limit(20)
    ).all()
    return {
        "has_demo_data": bool(org and org.has_demo_data),
        "import_jobs": [
            {
                "id": j.id,
                "filename": j.filename,
                "target_entity": j.target_entity,
                "total_rows": j.total_rows,
                "imported_rows": j.imported_rows,
                "skipped_duplicates": j.skipped_duplicates,
                "error_count": j.error_count,
                "errors": j.errors_json,
                "status": j.status,
                "created_at": j.created_at,
            }
            for j in jobs
        ],
    }


MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


async def _read_validated_upload(file: UploadFile) -> bytes:
    filename = (file.filename or "").lower()
    if not filename.endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Only .csv, .xlsx, and .xls files are permitted.",
        )
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File exceeds maximum allowed upload size of 10 MB.",
        )
    return content


@router.post("/preview")
async def preview_file(
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    file: UploadFile = File(...),
):
    content = await _read_validated_upload(file)
    try:
        return preview_upload(file.filename or "upload.csv", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse uploaded file: {exc}") from exc


@router.post("/import/products")
async def import_products(
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_INVENTORY_MANAGER))],
    file: UploadFile = File(...),
    column_mapping: str = Form(default="{}"),
    db: Session = Depends(get_db),
):
    content = await _read_validated_upload(file)
    try:
        mapping = json.loads(column_mapping) if column_mapping else {}
        df = parse_tabular_file(file.filename or "upload.csv", content)
        # Auto-map exact or lowercased column names if mapping not provided
        if not mapping:
            col_lookup = {str(c).strip().lower(): str(c) for c in df.columns}
            for field in (
                "name",
                "sku",
                "category",
                "purchase_price",
                "selling_price",
                "current_stock",
                "reorder_level",
                "lead_time_days",
                "warehouse",
                "supplier",
                "description",
            ):
                if field in col_lookup:
                    mapping[field] = col_lookup[field]
        job = import_products_dataframe(
            db=db,
            organization_id=ctx.organization_id,
            user_id=ctx.user_id,
            filename=file.filename or "upload.csv",
            df=df,
            column_mapping=mapping,
        )
        return {
            "id": job.id,
            "filename": job.filename,
            "total_rows": job.total_rows,
            "imported_rows": job.imported_rows,
            "skipped_duplicates": job.skipped_duplicates,
            "error_count": job.error_count,
            "errors": job.errors_json,
            "status": job.status,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Import failed: {exc}") from exc


@router.post("/demo/reset")
def reset_demo_dataset(
    ctx: Annotated[CurrentContext, Depends(require_roles("BUSINESS_ADMIN", "SUPER_ADMIN"))],
    db: Session = Depends(get_db),
):
    return seed_demo_organization(db, ctx.organization_id, user_id=ctx.user_id, reset=True)


@router.delete("/demo")
def remove_demo_dataset(
    ctx: Annotated[CurrentContext, Depends(require_roles("BUSINESS_ADMIN", "SUPER_ADMIN"))],
    db: Session = Depends(get_db),
):
    clear_demo_data(db, ctx.organization_id)
    return {"status": "cleared"}
