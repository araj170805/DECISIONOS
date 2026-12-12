from datetime import datetime, timedelta, timezone
import math
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sqlalchemy import select
from sqlalchemy.orm import Session
from statsmodels.tsa.holtwinters import SimpleExpSmoothing

from app.models import (
    BusinessPreference,
    Inventory,
    Product,
    ProductCategory,
    Sale,
    SaleItem,
    Supplier,
    Warehouse,
)


def get_active_safety_stock_days(db: Session, organization_id: str) -> int:
    pref = db.scalar(
        select(BusinessPreference).where(
            BusinessPreference.organization_id == organization_id,
            BusinessPreference.pref_key == "safety_stock_days",
            BusinessPreference.is_active.is_(True),
        )
    )
    if pref:
        try:
            val = int(float(pref.pref_value))
            if 1 <= val <= 90:
                return val
        except ValueError:
            pass
    return 5


def _compute_forecast_from_data(
    product: Product,
    current_stock: int,
    cat_name: str,
    wh_name: str,
    sup: Supplier | None,
    sales_rows: list[tuple],
    safety_days: int,
    now: datetime,
) -> dict:
    if not sales_rows:
        return {
            "product_id": product.id,
            "sku": product.sku,
            "product_name": product.name,
            "category_name": cat_name,
            "warehouse_name": wh_name,
            "supplier_id": sup.id if sup else None,
            "supplier_name": sup.name if sup else "Unassigned",
            "unit_cost": product.purchase_price,
            "current_stock": current_stock,
            "avg_daily_sales": 0.0,
            "recent_demand_trend_pct": 0.0,
            "forecast_daily_demand": 0.0,
            "forecast_30d_demand": 0.0,
            "lead_time_days": product.lead_time_days,
            "safety_stock_days": safety_days,
            "safety_stock_units": 0,
            "estimated_days_until_stockout": None,
            "estimated_stockout_date": None,
            "risk_level": "Critical" if current_stock == 0 else ("Medium" if current_stock <= product.reorder_level else "Low"),
            "recommended_reorder_qty": max(0, product.reorder_level * 2 - current_stock) if current_stock <= product.reorder_level else 0,
            "model_used": "Rule-Based Reorder Baseline (No Sales History)",
            "model_limitations": "Zero historical sales records in the past 45 days. Cannot fit statistical demand model; falling back to configured reorder threshold.",
            "explanation": (
                f"Stock is {'0 (out of stock)' if current_stock == 0 else f'{current_stock} units'} with no recorded sales in the last 45 days."
            ),
            "data_points_used": 0,
            "is_demo": product.is_demo,
        }

    df = pd.DataFrame(
        [{"date": dt.date() if hasattr(dt, "date") else dt, "qty": int(q)} for dt, q in sales_rows]
    )
    daily = df.groupby("date")["qty"].sum()
    full_idx = pd.date_range(start=daily.index.min(), end=now.date(), freq="D").date
    daily = daily.reindex(full_idx, fill_value=0)
    values = daily.to_numpy(dtype=float)
    n_days = len(values)
    nonzero_days = int(np.count_nonzero(values))

    avg_daily = float(np.mean(values))
    if n_days >= 14:
        recent_7 = float(np.mean(values[-7:]))
        prior_7 = float(np.mean(values[-14:-7]))
        trend_pct = round(((recent_7 - prior_7) / prior_7) * 100, 1) if prior_7 > 0 else 0.0
    else:
        trend_pct = 0.0

    if n_days >= 21 and nonzero_days >= 5 and np.std(values) > 0:
        try:
            fit = SimpleExpSmoothing(values, initialization_method="estimated").fit(optimized=True)
            forecast_daily = max(0.0, float(fit.forecast(1)[0]))
            model_used = "Statsmodels Exponential Smoothing (SES)"
            model_limitations = f"Trained on {n_days} days ({nonzero_days} active sales days). Captures recent level shifts; does not model long-term annual seasonality."
        except Exception:
            forecast_daily = float(np.mean(values[-7:]))
            model_used = "7-Day Moving Average (SES Fallback)"
            model_limitations = f"Exponential smoothing failed to converge on {n_days} days; using 7-day moving average."
    elif n_days >= 7 and nonzero_days >= 3:
        X = np.arange(n_days).reshape(-1, 1)
        reg = LinearRegression().fit(X, values)
        next_pred = max(0.0, float(reg.predict(np.array([[n_days]]))[0]))
        ma7 = float(np.mean(values[-7:]))
        forecast_daily = round(0.5 * next_pred + 0.5 * ma7, 3)
        model_used = "Scikit-learn Linear Trend + 7d Moving Average"
        model_limitations = f"Only {n_days} days of sales history available (<21 days). Trend extrapolation may overreact to short-term spikes."
    else:
        forecast_daily = avg_daily
        model_used = "Simple Moving Average"
        model_limitations = f"Insufficient historical data ({n_days} days, {nonzero_days} active days). Statistical confidence is low."

    forecast_daily = round(max(0.0, forecast_daily), 2)
    forecast_30d = round(forecast_daily * 30, 1)
    safety_stock_units = int(math.ceil(forecast_daily * safety_days))

    if forecast_daily > 0:
        days_until_stockout = round(current_stock / forecast_daily, 1)
        stockout_date = (now + timedelta(days=days_until_stockout)).date().isoformat()
    else:
        days_until_stockout = None
        stockout_date = None

    lead_time = product.lead_time_days
    target_cover_days = lead_time + safety_days + 14
    target_units = math.ceil(forecast_daily * target_cover_days)
    recommended_reorder = max(0, target_units - current_stock)

    if current_stock <= 0:
        risk_level = "Critical"
        explanation = (
            f"Out of stock (0 units) while forecasted demand is {forecast_daily:.1f} units/day. "
            f"Immediate replenishment of {recommended_reorder} units required (covers {lead_time}d lead time + {safety_days}d safety stock + 14d cycle)."
        )
    elif days_until_stockout is not None and days_until_stockout <= lead_time:
        risk_level = "Critical"
        explanation = (
            f"Stock ({current_stock} units) covers ~{days_until_stockout:.1f} days, which is below supplier lead time ({lead_time} days). "
            f"Stockout is projected before an order placed today arrives. Safety stock buffer = {safety_days} days ({safety_stock_units} units)."
        )
    elif days_until_stockout is not None and days_until_stockout <= (lead_time + safety_days):
        risk_level = "High"
        explanation = (
            f"Stock ({current_stock} units) covers ~{days_until_stockout:.1f} days, penetrating the {safety_days}-day safety stock buffer "
            f"({lead_time}d lead time + {safety_days}d safety = {lead_time + safety_days}d threshold). Recommend ordering {recommended_reorder} units."
        )
    elif (days_until_stockout is not None and days_until_stockout <= (lead_time + safety_days + 10)) or current_stock <= product.reorder_level:
        risk_level = "Medium"
        explanation = (
            f"Stock ({current_stock} units) covers ~{days_until_stockout or 'N/A'} days; approaching reorder threshold ({product.reorder_level} units) "
            f"under {safety_days}-day safety stock policy."
        )
    else:
        risk_level = "Low"
        explanation = (
            f"Healthy coverage of ~{days_until_stockout or 'N/A'} days at {forecast_daily:.1f} units/day "
            f"(above {lead_time}d lead time + {safety_days}d safety stock)."
        )

    return {
        "product_id": product.id,
        "sku": product.sku,
        "product_name": product.name,
        "category_name": cat_name,
        "warehouse_name": wh_name,
        "supplier_id": sup.id if sup else None,
        "supplier_name": sup.name if sup else "Unassigned",
        "unit_cost": product.purchase_price,
        "current_stock": current_stock,
        "avg_daily_sales": round(avg_daily, 2),
        "recent_demand_trend_pct": trend_pct,
        "forecast_daily_demand": forecast_daily,
        "forecast_30d_demand": forecast_30d,
        "lead_time_days": lead_time,
        "safety_stock_days": safety_days,
        "safety_stock_units": safety_stock_units,
        "estimated_days_until_stockout": days_until_stockout,
        "estimated_stockout_date": stockout_date,
        "risk_level": risk_level,
        "recommended_reorder_qty": recommended_reorder,
        "model_used": model_used,
        "model_limitations": model_limitations,
        "explanation": explanation,
        "data_points_used": n_days,
        "is_demo": product.is_demo,
    }


def compute_product_forecast(
    db: Session,
    organization_id: str,
    product: Product,
    safety_stock_days_override: int | None = None,
) -> dict:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=45)
    inv_records = db.scalars(
        select(Inventory).where(
            Inventory.organization_id == organization_id,
            Inventory.product_id == product.id,
        )
    ).all()
    current_stock = sum(i.quantity_on_hand for i in inv_records)
    cat = db.scalar(select(ProductCategory).where(ProductCategory.id == product.category_id)) if product.category_id else None
    wh = db.scalar(select(Warehouse).where(Warehouse.id == product.warehouse_id)) if product.warehouse_id else None
    sup = db.scalar(select(Supplier).where(Supplier.id == product.supplier_id)) if product.supplier_id else None
    sales_rows = db.execute(
        select(Sale.sale_date, SaleItem.quantity)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .where(
            SaleItem.organization_id == organization_id,
            SaleItem.product_id == product.id,
            Sale.sale_date >= cutoff,
        )
        .order_by(Sale.sale_date.asc())
    ).all()
    safety_days = (
        safety_stock_days_override
        if safety_stock_days_override is not None
        else get_active_safety_stock_days(db, organization_id)
    )
    return _compute_forecast_from_data(
        product=product,
        current_stock=current_stock,
        cat_name=cat.name if cat else "Uncategorized",
        wh_name=wh.name if wh else "Unassigned",
        sup=sup,
        sales_rows=sales_rows,
        safety_days=safety_days,
        now=now,
    )


def compute_inventory_forecasts(
    db: Session,
    organization_id: str,
    safety_stock_days_override: int | None = None,
) -> list[dict]:
    """Bulk-preloaded forecasting (O(1) DB queries regardless of SKU count)."""
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=45)

    products = db.scalars(select(Product).where(Product.organization_id == organization_id)).all()
    if not products:
        return []

    safety_days = (
        safety_stock_days_override
        if safety_stock_days_override is not None
        else get_active_safety_stock_days(db, organization_id)
    )
    cats = {c.id: c.name for c in db.scalars(select(ProductCategory).where(ProductCategory.organization_id == organization_id)).all()}
    whs = {w.id: w.name for w in db.scalars(select(Warehouse).where(Warehouse.organization_id == organization_id)).all()}
    sups = {s.id: s for s in db.scalars(select(Supplier).where(Supplier.organization_id == organization_id)).all()}

    stock_map: dict[str, int] = {}
    for inv in db.scalars(select(Inventory).where(Inventory.organization_id == organization_id)).all():
        stock_map[inv.product_id] = stock_map.get(inv.product_id, 0) + inv.quantity_on_hand

    sales_by_prod: dict[str, list[tuple]] = {}
    all_sales = db.execute(
        select(SaleItem.product_id, Sale.sale_date, SaleItem.quantity)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .where(
            SaleItem.organization_id == organization_id,
            Sale.sale_date >= cutoff,
        )
        .order_by(Sale.sale_date.asc())
    ).all()
    for pid, dt, qty in all_sales:
        sales_by_prod.setdefault(pid, []).append((dt, qty))

    results = [
        _compute_forecast_from_data(
            product=p,
            current_stock=stock_map.get(p.id, 0),
            cat_name=cats.get(p.category_id or "", "Uncategorized"),
            wh_name=whs.get(p.warehouse_id or "", "Unassigned"),
            sup=sups.get(p.supplier_id or ""),
            sales_rows=sales_by_prod.get(p.id, []),
            safety_days=safety_days,
            now=now,
        )
        for p in products
    ]
    risk_rank = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    results.sort(key=lambda r: (risk_rank.get(r["risk_level"], 9), r["estimated_days_until_stockout"] or 9999))
    return results
