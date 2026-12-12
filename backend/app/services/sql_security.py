from decimal import Decimal
import re
import sqlparse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings

ALLOWED_ANALYST_TABLES = {
    "products",
    "product_categories",
    "warehouses",
    "inventory",
    "inventory_movements",
    "suppliers",
    "customers",
    "sales",
    "sale_items",
    "orders",
    "order_items",
    "purchase_orders",
    "purchase_order_items",
    "route_plans",
}

FORBIDDEN_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "REPLACE",
    "GRANT",
    "REVOKE",
    "ATTACH",
    "DETACH",
    "PRAGMA",
    "COPY",
    "EXEC",
    "EXECUTE",
    "CALL",
    "MERGE",
    "VACUUM",
    "REINDEX",
}

FORBIDDEN_FUNCTIONS = {
    "pg_sleep",
    "dblink",
    "lo_import",
    "lo_export",
    "pg_read_file",
    "pg_ls_dir",
    "load_extension",
}


class SQLValidationError(ValueError):
    pass


def get_analyst_schema_description() -> str:
    return """Allowed Analytical Tables (every table has column `organization_id` VARCHAR(36) — ALWAYS filter by `organization_id = :org_id`):
- products (id, organization_id, category_id, supplier_id, warehouse_id, name, sku, purchase_price, selling_price, reorder_level, lead_time_days, is_demo, created_at)
- product_categories (id, organization_id, name, description)
- warehouses (id, organization_id, name, code, city, state, capacity_units)
- inventory (id, organization_id, product_id, warehouse_id, quantity_on_hand, reserved_quantity, max_stock_level)
- inventory_movements (id, organization_id, product_id, warehouse_id, movement_type, quantity_change, reference_type, created_at)
- suppliers (id, organization_id, name, city, default_lead_time_days, reliability_score)
- customers (id, organization_id, name, segment, city)
- sales (id, organization_id, warehouse_id, customer_id, sale_number, sale_date, total_amount, total_cost, channel)
- sale_items (id, organization_id, sale_id, product_id, quantity, unit_price, unit_cost, line_total)
- orders (id, organization_id, customer_id, warehouse_id, order_number, status, total_amount, order_date)
- order_items (id, organization_id, order_id, product_id, quantity, unit_price)
- purchase_orders (id, organization_id, po_number, supplier_id, warehouse_id, status, subtotal, tax_amount, total_amount, ai_generated, created_at)
- purchase_order_items (id, organization_id, purchase_order_id, product_id, quantity, unit_cost, line_total)
- route_plans (id, organization_id, warehouse_id, name, routing_provider, original_distance_km, optimized_distance_km, status, created_at)
"""


def _extract_cte_names(sql: str) -> set[str]:
    return {m.lower() for m in re.findall(r"(?:WITH|,)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+AS\s*\(", sql, flags=re.IGNORECASE)}


def _extract_referenced_tables(sql: str) -> set[str]:
    # Strip quoted string literals before extracting FROM / JOIN targets
    stripped = re.sub(r"'[^']*'", "''", sql)
    matches = re.findall(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_\.]*)", stripped, flags=re.IGNORECASE)
    tables = set()
    for m in matches:
        # Take unqualified or schema-qualified table name
        tables.add(m.lower())
    return tables


def validate_and_prepare_sql(raw_sql: str, max_rows: int = 500) -> str:
    if not raw_sql or not raw_sql.strip():
        raise SQLValidationError("SQL query is empty.")

    cleaned = raw_sql.strip()
    cleaned = re.sub(r"^```(?:sql)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    cleaned = cleaned.rstrip(";").strip()

    if "--" in cleaned or "/*" in cleaned or "*/" in cleaned:
        raise SQLValidationError("SQL comments (-- or /* */) are not permitted.")

    parsed = sqlparse.parse(cleaned)
    if len(parsed) != 1:
        raise SQLValidationError("Only a single SQL statement is permitted.")

    stmt = parsed[0]
    stmt_type = stmt.get_type()
    if stmt_type != "SELECT":
        raise SQLValidationError(f"Only SELECT statements are permitted (received: {stmt_type}).")

    upper_tokens = [tok.value.upper() for tok in stmt.flatten() if not tok.is_whitespace]
    for kw in FORBIDDEN_KEYWORDS:
        if kw in upper_tokens:
            raise SQLValidationError(f"Forbidden SQL keyword detected: {kw}")

    lower_sql = cleaned.lower()
    for fn in FORBIDDEN_FUNCTIONS:
        if re.search(rf"\b{re.escape(fn)}\s*\(", lower_sql):
            raise SQLValidationError(f"Forbidden SQL function detected: {fn}")

    # Strict whitelist enforcement for referenced tables (excluding local CTE aliases)
    cte_names = _extract_cte_names(cleaned)
    referenced_tables = _extract_referenced_tables(cleaned)
    if not referenced_tables:
        raise SQLValidationError("Query must reference at least one allowed business table.")
    for tbl in referenced_tables:
        if tbl in cte_names:
            continue
        if tbl not in ALLOWED_ANALYST_TABLES:
            raise SQLValidationError(f"Access to table '{tbl}' is not permitted in AI Analyst.")

    if ":org_id" not in cleaned:
        raise SQLValidationError(
            "Query must enforce organization-level isolation using ':org_id' parameter."
        )

    if not re.search(r"\bLIMIT\s+\d+\b", cleaned, flags=re.IGNORECASE):
        cleaned = f"{cleaned} LIMIT {int(max_rows)}"

    return cleaned


def execute_safe_analyst_sql(
    readonly_db: Session,
    sql_query: str,
    organization_id: str,
) -> tuple[str, list[dict], list[str]]:
    settings = get_settings()
    safe_sql = validate_and_prepare_sql(sql_query, max_rows=settings.ANALYST_MAX_ROWS)
    result = readonly_db.execute(text(safe_sql), {"org_id": organization_id})
    columns = list(result.keys())
    rows = []
    for raw_row in result.fetchmany(settings.ANALYST_MAX_ROWS):
        row_dict = {}
        for idx, col in enumerate(columns):
            val = raw_row[idx]
            if isinstance(val, Decimal):
                val = float(val)
            elif hasattr(val, "isoformat"):
                val = val.isoformat()
            elif isinstance(val, (bytes, bytearray)):
                val = val.decode("utf-8", errors="ignore")
            row_dict[col] = val
        rows.append(row_dict)
    return safe_sql, rows, columns
