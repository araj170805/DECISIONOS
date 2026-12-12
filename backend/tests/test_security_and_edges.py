import io
import pytest
from fastapi.testclient import TestClient

from app.core.middleware import RateLimitMiddleware
from app.main import app
from app.services.sql_security import SQLValidationError, validate_and_prepare_sql


def _register_org(client: TestClient, email: str, org_name: str):
    r = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Audit User",
            "organization_name": org_name,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_health_and_security_headers(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"


def test_sql_whitelist_and_injection_blocking():
    blocked_queries = [
        "SELECT * FROM agent_memories WHERE organization_id = :org_id",
        "SELECT * FROM users WHERE organization_id = :org_id",
        "SELECT * FROM products WHERE organization_id = :org_id UNION SELECT id, email FROM users",
        "SELECT pg_sleep(5) FROM products WHERE organization_id = :org_id",
        "INSERT INTO products (id, organization_id, name, sku) VALUES ('1', :org_id, 'x', 'y')",
        "SELECT * FROM products",  # missing :org_id
        "SELECT * FROM products WHERE organization_id = :org_id; DELETE FROM sales",
    ]
    for q in blocked_queries:
        with pytest.raises(SQLValidationError):
            validate_and_prepare_sql(q)

    # Valid CTE query referencing allowed tables must pass
    cte_sql = (
        "WITH top_sales AS (SELECT product_id, SUM(quantity) AS qty FROM sale_items "
        "WHERE organization_id = :org_id GROUP BY product_id) "
        "SELECT p.name, ts.qty FROM top_sales ts JOIN products p ON ts.product_id = p.id "
        "WHERE p.organization_id = :org_id"
    )
    validated = validate_and_prepare_sql(cte_sql)
    assert "LIMIT" in validated


def test_edge_cases_stock_upload_and_duplicate_po_submission(client):
    org_a = _register_org(client, "edge_a@example.com", "Edge Alpha")
    org_b = _register_org(client, "edge_b@example.com", "Edge Beta")
    h_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    # Unauthenticated access -> 401
    assert client.get("/api/dashboard/overview").status_code == 401

    # Seed Org A
    assert client.post("/api/auth/demo-seed", headers=h_a).status_code == 200

    # Dashboard warehouse filter & date ranges
    ov = client.get("/api/dashboard/overview?range=7d", headers=h_a)
    assert ov.status_code == 200
    whs = ov.json()["warehouses"]
    assert len(whs) >= 1
    ov_wh = client.get(f"/api/dashboard/overview?range=30d&warehouse_id={whs[0]['id']}", headers=h_a)
    assert ov_wh.status_code == 200

    # Profile update
    me_upd = client.patch("/api/auth/me", headers=h_a, json={"full_name": "Updated Audit User"})
    assert me_upd.status_code == 200
    assert me_upd.json()["full_name"] == "Updated Audit User"

    # Negative stock & zero delta adjustments blocked
    prods = client.get("/api/inventory/products", headers=h_a).json()["items"]
    pid = prods[0]["id"]
    zero_adj = client.post("/api/inventory/adjust", headers=h_a, json={"product_id": pid, "quantity_change": 0})
    assert zero_adj.status_code == 400
    neg_adj = client.post("/api/inventory/adjust", headers=h_a, json={"product_id": pid, "quantity_change": -99999})
    assert neg_adj.status_code == 400

    # Cross-org IDOR protection: Org B cannot read or delete Org A product
    assert client.get(f"/api/inventory/products/{pid}", headers=h_b).status_code == 404
    assert client.delete(f"/api/inventory/products/{pid}", headers=h_b).status_code == 404

    # Invalid file upload extension & empty file rejected
    bad_ext = client.post(
        "/api/data-sources/import/products",
        headers=h_a,
        files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert bad_ext.status_code == 400
    empty_csv = client.post(
        "/api/data-sources/import/products",
        headers=h_a,
        files={"file": ("empty.csv", io.BytesIO(b""), "text/csv")},
    )
    assert empty_csv.status_code == 400

    # Duplicate PO submission prevented
    sups = client.get("/api/inventory/suppliers", headers=h_a).json()
    po_draft = client.post(
        "/api/orders",
        headers=h_a,
        json={"supplier_id": sups[0]["id"], "items": [{"product_id": pid, "quantity": 10}], "submit_for_approval": False},
    )
    assert po_draft.status_code == 201
    po_id = po_draft.json()["id"]
    assert client.post(f"/api/orders/{po_id}/submit", headers=h_a).status_code == 200
    dup_sub = client.post(f"/api/orders/{po_id}/submit", headers=h_a)
    assert dup_sub.status_code == 400


def test_rate_limiter_enforces_429(client):
    # Find RateLimitMiddleware instance and temporarily tighten auth_limit for test
    middleware_obj = app.middleware_stack
    rate_mw = None
    cur = middleware_obj
    while cur is not None:
        if isinstance(cur, RateLimitMiddleware):
            rate_mw = cur
            break
        cur = getattr(cur, "app", None)

    assert rate_mw is not None
    orig_limit = rate_mw.auth_limit
    rate_mw.reset()
    rate_mw.auth_limit = 3
    try:
        for _ in range(3):
            r = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "bad"})
            assert r.status_code == 401
        r_429 = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "bad"})
        assert r_429.status_code == 429
        assert "Retry-After" in r_429.headers
    finally:
        rate_mw.auth_limit = orig_limit
        rate_mw.reset()
